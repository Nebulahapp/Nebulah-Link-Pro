"""Synthetic host proof of plugin inspection and fail-closed runtime boundaries."""
import hashlib
import struct
import unittest
from pathlib import Path
from unittest.mock import patch
from test_game_candidates import Console
from test_game_catalog import game_fixture
from diagnostics import BridgeDiagnostic


class RuntimeConsole(Console):
    def __init__(self):
        super().__init__()
        self.runtime_ready = True
        self.component_ready = False
        self.force_supported = False
        self.managed = set()
        self.released = set()
        self.forced = set()
        self.loaded = set()
        self.load_error = None
        self.unload_error = None
        self.force_error = None
        self.load_arguments = None

    def adapter(self, action, **kwargs):
        if action == 'browse':
            self.calls.append(action)
            parent=kwargs['path'].casefold()
            return {'files':[{'name':path,'directory':False,'size':len(data)}
                             for path,data in self.files.items() if path.casefold().startswith(parent) and '\\' not in path[len(kwargs['path']):]]}
        if action == 'download-file':
            self.calls.append(action)
            Path(kwargs['local']).write_bytes(self.files[kwargs['path']])
            return {'ok':True}
        if action == 'upload-file':
            self.calls.append(action)
            self.files[kwargs['path']]=Path(kwargs['local']).read_bytes()
            return {'ok':True}
        if action == 'verify-upload':
            self.calls.append(action)
            data=self.files[kwargs['path']]
            if len(data)!=kwargs['size']:raise ValueError('Remote size changed')
            return {'sha256':hashlib.sha256(data).hexdigest()}
        if action == 'delete-file':
            self.calls.append(action)
            del self.files[kwargs['path']]
            return {'ok':True}
        if action == 'notify':
            self.calls.append(action)
            return {'accepted':True}
        if action == 'plugin-probe':
            self.calls.append(action)
            return {'ready': self.runtime_ready}
        if action == 'component-probe':
            self.calls.append(action)
            return {'ready': self.component_ready, 'force_release': self.force_supported}
        if action in ('plugin-load', 'component-load'):
            self.calls.append(action)
            self.load_arguments = kwargs
            name = kwargs['path'].rsplit('\\', 1)[-1]
            self.loaded.add(name)
            if action == 'component-load':self.managed.add(name)
            if self.load_error: raise self.load_error
            return {'ok': True, 'name': name, 'state': 'loaded',
                    'runtime_path': kwargs['path'], 'path_mode': 'selected-path'}
        if action == 'plugins':
            self.calls.append(action)
            return {'state':'observed','modules':[{'name':name} for name in sorted(self.loaded)]}
        if action == 'component-state':
            self.calls.append(action)
            name=kwargs['name']
            return {'state': 3 if name in self.forced else 2 if name in self.released else 1 if name in self.managed else 0}
        if action == 'component-force-release':
            self.calls.append(action)
            self.forced.add(kwargs['name'])
            if self.force_error:raise self.force_error
            self.loaded.remove(kwargs['name'])
            self.managed.discard(kwargs['name'])
            return {'ok': True, 'name': kwargs['name'], 'state': 'unloaded'}
        if action in ('plugin-unload', 'component-unload'):
            self.calls.append(action)
            if self.unload_error: raise self.unload_error
            self.loaded.remove(kwargs['name'])
            self.managed.discard(kwargs['name'])
            return {'ok': True, 'name': kwargs['name'], 'state': 'unloaded'}
        return super().adapter(action, **kwargs)


class PluginAdapterTests(unittest.TestCase):
    def _enable_internal_unload(self):
        # Preserve adapter-specific tests while the public route is gated.
        for target, value in (('server.BETA_GATED_ACTIONS', frozenset()),
                              ('plugin_adapter.BETA_DIRECT_UNLOAD', True)):
            override = patch(target, value)
            override.start()
            self.addCleanup(override.stop)

    def setUp(self):
        self.bridge=Console()
        self.addCleanup(self.bridge.test_workspace.cleanup)
        self.addCleanup(self.bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        self.bridge.files['Test:\\plugin.xex']=bytes(plugin)

    def test_capabilities_require_live_probe(self):
        self.bridge.target = None
        result=self.bridge.dispatch('plugins/capabilities',{})
        self.assertTrue(result['inspect'])
        for key in ('load','unload','install','slots'):self.assertIs(result[key],False)
        self.assertEqual(self.bridge.calls,[])
        self.bridge.target = 'test-console'
        with patch.object(self.bridge, 'adapter', return_value={'ready': False}) as probe:
            result=self.bridge.dispatch('plugins/capabilities',{})
        self.assertFalse(result['load'])
        probe.assert_called_once_with('plugin-probe')

    def test_beta_gate_rejects_untested_writes_before_console_io(self):
        from server import BETA_GATED_ACTIONS
        self.assertIn('plugins/force-release', BETA_GATED_ACTIONS)
        for action in BETA_GATED_ACTIONS:
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, 'paused for the public beta'):
                self.bridge.dispatch(action, {'confirmed': True})
        self.assertEqual(self.bridge.calls, [])
        self.assertFalse(self.bridge.dispatch('plugins/capabilities', {})['unload'])
        probe=RuntimeConsole();self.addCleanup(probe.test_workspace.cleanup);self.addCleanup(probe.companion.reset)
        probe.component_ready=True;probe.force_supported=True
        self.assertFalse(probe.dispatch('plugins/capabilities', {})['force_release'])

    def test_plugin_inspection_reads_actual_bytes_and_saves_no_launch_ticket(self):
        result=self.bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})
        self.assertTrue(result['plugin'])
        self.assertFalse(result['runtime_available'])
        self.assertFalse(result['install_available'])
        self.assertEqual(self.bridge.calls,['receive','plugin-probe'])
        self.assertEqual(self.bridge.tickets,{})
        self.assertEqual(self.bridge.game_inspections,{})
        files=self.bridge.dispatch('plugins/library',{})['files']
        self.assertEqual(files[0]['inspection']['sha256'],result['sha256'])
        self.assertEqual(self.bridge.calls,['receive','plugin-probe'])
        self.assertNotIn('review_status',files[0]['inspection'])

    def test_forget_inspected_plugin_removes_only_local_entry(self):
        result=self.bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})
        self.bridge.drives=[]  # A removed USB root must not trap its stale card.
        calls=list(self.bridge.calls)
        with self.assertRaises(ValueError):
            self.bridge.dispatch('plugins/forget',{'path':'Test:\\plugin.xex','sha256':'0'*64})
        self.assertEqual(len(self.bridge.dispatch('plugins/library',{})['files']),1)
        self.assertEqual(self.bridge.dispatch('plugins/forget',{'path':'Test:\\plugin.xex','sha256':result['sha256']}),{'removed':True})
        self.assertEqual(self.bridge.dispatch('plugins/library',{}),{'files':[]})
        self.assertIn('Test:\\plugin.xex',self.bridge.files)
        self.assertEqual(self.bridge.calls,calls)

    def test_forget_refuses_other_path_and_game_inspection(self):
        result=self.bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})
        with self.assertRaises(ValueError):
            self.bridge.dispatch('plugins/forget',{'path':'Test:\\other.xex','sha256':result['sha256']})
        with self.assertRaises(ValueError):
            self.bridge.dispatch('plugins/forget',{'path':'Test:\\..\\plugin.xex','sha256':result['sha256']})
        self.bridge.files['Test:\\game.xex']=game_fixture()
        game=self.bridge.inspect('Test:\\game.xex')
        self.bridge.workspace().store.record_inspection(self.bridge.target,'Test:\\game.xex',game)
        with self.assertRaises(ValueError):
            self.bridge.dispatch('plugins/forget',{'path':'Test:\\game.xex','sha256':game['hash']})
        self.assertEqual(len(self.bridge.dispatch('plugins/library',{})['files']),1)

    def test_titles_and_unknown_roots_are_refused_as_plugin_files(self):
        with self.assertRaises(ValueError):self.bridge.dispatch('plugins/inspect',{'path':'Test:\\unknown.xex'})
        with self.assertRaises(ValueError):self.bridge.dispatch('plugins/inspect',{'path':'Other:\\plugin.xex'})
        self.assertEqual(self.bridge.dispatch('plugins/library',{}),{'files':[]})

    def test_claimed_client_capabilities_never_enable_runtime_operations(self):
        for action in ('load','unload','slots','install'):
            with self.subTest(action=action),self.assertRaises(ValueError):
                self.bridge.dispatch('plugins/'+action,{'path':'Test:\\plugin.xex','confirmed':True,'capabilities':{'load':True}})
        self.assertEqual(self.bridge.calls,[])

    def test_load_rechecks_exact_bytes_and_uses_only_module_adapter(self):
        self._enable_internal_unload()
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        bridge.files['Test:\\plugin.xex']=bytes(plugin)
        observed=bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})
        self.assertTrue(bridge.dispatch('plugins/capabilities',{})['load'])
        with self.assertRaisesRegex(ValueError,'Confirm'):
            bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':observed['sha256']})
        with self.assertRaises(BridgeDiagnostic) as changed:
            bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':'0'*64,'confirmed':True})
        self.assertEqual(changed.exception.code,'MODULE_FILE_CHANGED')
        self.assertEqual(bridge.calls.count('plugin-load'),0)
        result=bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':observed['sha256'],'confirmed':True})
        self.assertEqual(result['state'],'loaded')
        self.assertEqual(result['runtime_path'],'Test:\\plugin.xex')
        self.assertEqual(bridge.load_arguments,{'path':'Test:\\plugin.xex','sha256':observed['sha256'],'size':len(plugin)})
        self.assertEqual(bridge.plugin_managed['plugin.xex']['sha256'],observed['sha256'])
        self.assertNotIn('launch',bridge.calls)
        self.assertEqual(bridge.calls.count('plugin-load'),1)
        unloaded=bridge.dispatch('plugins/unload',{'name':'plugin.xex','confirmed':True})
        self.assertEqual(unloaded['state'],'unloaded')
        self.assertNotIn('plugin.xex',bridge.plugin_managed)

    def test_duplicate_load_is_blocked_before_jrpc_call(self):
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        bridge.files['Test:\\plugin.xex']=bytes(plugin)
        digest=bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})['sha256']
        bridge.loaded.add('plugin.xex')
        with self.assertRaises(BridgeDiagnostic) as caught:
            bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':digest,'confirmed':True})
        self.assertEqual(caught.exception.code,'MODULE_ALREADY_LOADED')
        self.assertEqual(bridge.calls.count('plugin-load'),0)

    def test_component_route_only_unloads_managed_observed_module(self):
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        bridge.component_ready=True
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        bridge.files['Test:\\plugin.xex']=bytes(plugin)
        digest=bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})['sha256']
        loaded=bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':digest,
                                               'confirmed':True,'route':'component'})
        self.assertEqual(loaded['route'],'component')
        self.assertEqual(bridge.calls.count('component-load'),1)
        self.assertEqual(bridge.dispatch('plugins/managed-state',{'name':'plugin.xex'})['state'],'managed')
        self.assertEqual(bridge.dispatch('plugins/unload',{'name':'plugin.xex',
            'confirmed':True,'route':'component'})['state'],'unloaded')
        self.assertEqual(bridge.calls.count('component-unload'),1)
        with self.assertRaises(ValueError):bridge.dispatch('plugins/unload',{'name':'plugin.xex',
            'confirmed':True,'route':'component'})
        self.assertEqual(bridge.calls.count('component-unload'),1)

    def test_force_release_requires_failed_managed_unload_and_runs_once(self):
        self._enable_internal_unload()
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        bridge.component_ready=True;bridge.force_supported=True
        bridge.loaded.add('plugin.xex');bridge.managed.add('plugin.xex')
        request={'name':'plugin.xex','confirmed':True}
        with self.assertRaises(ValueError):bridge.dispatch('plugins/force-release',request)
        self.assertEqual(bridge.calls.count('component-force-release'),0)
        bridge.unload_error=BridgeDiagnostic('MODULE_UNLOAD_FAILED','module','x86','0x80131501','module-inventory','0x00000000')
        with self.assertRaises(BridgeDiagnostic):bridge.dispatch('plugins/unload',{**request,'route':'component'})
        bridge.released.add('plugin.xex')
        item=bridge.dispatch('plugins/list',{})['console']['items'][0]
        self.assertTrue(item['force_ready'])
        self.assertEqual(bridge.dispatch('plugins/managed-state',{'name':'plugin.xex'})['state'],'release-uncertain')
        self.assertEqual(bridge.dispatch('plugins/force-release',request)['state'],'unloaded')
        self.assertEqual(bridge.calls.count('component-force-release'),1)
        with self.assertRaises(ValueError):bridge.dispatch('plugins/force-release',request)
        self.assertEqual(bridge.calls.count('component-force-release'),1)

    def test_main_companion_uses_verified_temporary_copy_and_cleans_only_after_unload(self):
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        source='Test:\\NebulahCompanion.xex';bridge.files[source]=bytes(plugin)
        digest=bridge.dispatch('plugins/inspect',{'path':source})['sha256']
        result=bridge.dispatch('plugins/load',{'path':source,'sha256':digest,'confirmed':True,'route':'neighborhood'})
        runtime=result['runtime_path']
        self.assertRegex(runtime,r'^Test:\\NebulahCompanion-[0-9a-f]{16}\.xex$')
        self.assertLessEqual(len(runtime.rsplit('\\',1)[-1]),42)
        self.assertEqual(bridge.files[runtime],bridge.files[source])
        self.assertEqual(len(bridge.workspace().store.companion_runs(bridge.target)),1)
        from plugin_adapter import NeighborhoodPluginAdapter
        adapter=NeighborhoodPluginAdapter(bridge)
        self.assertEqual(adapter.cleanup_companion_runs(),{'removed':0,'pending':1})
        bridge.loaded.clear()
        original=bridge.files.pop(runtime)
        self.assertEqual(adapter.cleanup_companion_runs(),{'removed':0,'pending':1})
        bridge.files[runtime]=original
        self.assertEqual(adapter.cleanup_companion_runs(),{'removed':1,'pending':0})
        self.assertNotIn(runtime,bridge.files)
        self.assertIn(source,bridge.files)

    def test_unconfirmed_force_release_never_retries(self):
        self._enable_internal_unload()
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        bridge.component_ready=True;bridge.force_supported=True
        bridge.loaded.add('plugin.xex');bridge.managed.add('plugin.xex');bridge.released.add('plugin.xex')
        bridge.plugin_unload_uncertain.add('plugin.xex')
        bridge.force_error=BridgeDiagnostic('MODULE_UNLOAD_FAILED','module','x86','0x80131501','module-inventory','0x00000000')
        request={'name':'plugin.xex','confirmed':True}
        with self.assertRaises(BridgeDiagnostic):bridge.dispatch('plugins/force-release',request)
        self.assertIn('plugin.xex',bridge.plugin_force_attempted)
        with self.assertRaises(ValueError):bridge.dispatch('plugins/force-release',request)
        self.assertEqual(bridge.calls.count('component-force-release'),1)

    def test_component_route_accepts_nested_path_and_spaced_name(self):
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        bridge.component_ready=True
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        path='Test:\\Mod Folder\\Probe Tool.xex'
        bridge.files[path]=bytes(plugin)
        digest=bridge.dispatch('plugins/inspect',{'path':path})['sha256']
        loaded=bridge.dispatch('plugins/load',{'path':path,'sha256':digest,
                                               'confirmed':True,'route':'component'})
        self.assertEqual(loaded['name'],'Probe Tool.xex')
        self.assertEqual(bridge.dispatch('plugins/managed-state',{'name':loaded['name']})['state'],'managed')
        self.assertEqual(bridge.dispatch('plugins/unload',{'name':loaded['name'],
            'confirmed':True,'route':'component'})['state'],'unloaded')

    def test_accepted_unload_without_removal_disables_repeat_call(self):
        self._enable_internal_unload()
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        bridge.loaded.add('Myten_VIP.xex')
        bridge.plugin_managed['myten_vip.xex']={'path':'Test:\\Myten_VIP.xex','runtime_path':'Test:\\Myten_VIP.xex'}
        bridge.unload_error=BridgeDiagnostic('MODULE_UNLOAD_FAILED','module','x86','0x80131501','module-inventory','0x00000000')
        with self.assertRaises(BridgeDiagnostic):
            bridge.dispatch('plugins/unload',{'name':'Myten_VIP.xex','confirmed':True})
        self.assertEqual(bridge.calls.count('plugin-unload'),1)
        item=bridge.dispatch('plugins/list',{})['console']['items'][0]
        self.assertTrue(item['unload_uncertain'])
        self.assertEqual(bridge.plugin_unload_target,bridge.target)
        self.assertFalse(item['unload_ready'])
        with self.assertRaises(ValueError):
            bridge.dispatch('plugins/unload',{'name':'Myten_VIP.xex','confirmed':True})
        self.assertEqual(bridge.calls.count('plugin-unload'),1)
        bridge.loaded.clear()
        bridge.dispatch('plugins/list',{})
        self.assertEqual(bridge.plugin_unload_uncertain,set())

    def test_verified_usb_alias_is_reported_but_unexpected_runtime_path_is_rejected(self):
        class AliasConsole(RuntimeConsole):
            def adapter(self, action, **kwargs):
                result=super().adapter(action, **kwargs)
                if action == 'plugin-load':
                    result['runtime_path']='Usb:\\plugin.xex'
                    result['path_mode']='verified-usb-alias'
                return result
        bridge=AliasConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        bridge.files['Usb0:\\plugin.xex']=bytes(plugin)
        bridge.drives.append('Usb0:\\')
        digest=bridge.dispatch('plugins/inspect',{'path':'Usb0:\\plugin.xex'})['sha256']
        result=bridge.dispatch('plugins/load',{'path':'Usb0:\\plugin.xex','sha256':digest,'confirmed':True})
        self.assertEqual(result['runtime_path'],'Usb:\\plugin.xex')
        self.assertEqual(result['path_mode'],'verified-usb-alias')
        self.assertEqual(bridge.plugin_managed['plugin.xex']['runtime_path'],'Usb:\\plugin.xex')

        bridge.loaded.clear()
        bridge.plugin_managed.clear()
        original=bridge.adapter
        def wrong_path(action, **kwargs):
            result=original(action, **kwargs)
            if action == 'plugin-load':result['runtime_path']='Hdd:\\plugin.xex'
            return result
        with patch.object(bridge,'adapter',side_effect=wrong_path),self.assertRaisesRegex(ValueError,'path was not confirmed'):
            bridge.dispatch('plugins/load',{'path':'Usb0:\\plugin.xex','sha256':digest,'confirmed':True})
        self.assertNotIn('plugin.xex',bridge.plugin_managed)

    def test_unconfirmed_reply_with_observed_module_is_not_reported_as_failed(self):
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        bridge.files['Test:\\plugin.xex']=bytes(plugin)
        digest=bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})['sha256']
        bridge.load_error=BridgeDiagnostic('MODULE_LOAD_FAILED','module','x86','0x80131501')
        with self.assertRaises(BridgeDiagnostic) as caught:
            bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':digest,'confirmed':True})
        self.assertEqual(caught.exception.code,'MODULE_LOAD_UNCONFIRMED')
        self.assertEqual(caught.exception.hresult,'0x80131501')
        self.assertNotIn('plugin.xex',bridge.plugin_managed)

    def test_failed_reply_waits_for_delayed_inventory_without_reloading(self):
        class DelayedConsole(RuntimeConsole):
            def __init__(self):
                super().__init__()
                self.inventory_reads=0
            def adapter(self, action, **kwargs):
                if action == 'plugin-load':
                    self.calls.append(action)
                    raise BridgeDiagnostic('MODULE_LOAD_FAILED','module','x86','0x80131501')
                if action == 'plugins':
                    self.inventory_reads+=1
                    if self.inventory_reads == 3:self.loaded.add('plugin.xex')
                return super().adapter(action, **kwargs)
        bridge=DelayedConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        bridge.files['Test:\\plugin.xex']=bytes(plugin)
        digest=bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})['sha256']
        with patch('plugin_adapter.time.sleep') as sleep, self.assertRaises(BridgeDiagnostic) as caught:
            bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':digest,'confirmed':True})
        self.assertEqual(caught.exception.code,'MODULE_LOAD_UNCONFIRMED')
        self.assertEqual(bridge.calls.count('plugin-load'),1)
        self.assertEqual(bridge.inventory_reads,3)
        self.assertEqual(sleep.call_count,1)
        self.assertNotIn('plugin.xex',bridge.plugin_managed)

    def test_failed_reply_with_no_module_stays_failed_after_bounded_recheck(self):
        class MissingConsole(RuntimeConsole):
            def adapter(self, action, **kwargs):
                if action == 'plugin-load':
                    self.calls.append(action)
                    raise BridgeDiagnostic('MODULE_LOAD_FAILED','module','x86','0x80131501')
                return super().adapter(action, **kwargs)
        bridge=MissingConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        plugin=bytearray(game_fixture());struct.pack_into('>I',plugin,4,8)
        bridge.files['Test:\\plugin.xex']=bytes(plugin)
        digest=bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})['sha256']
        with patch('plugin_adapter.time.sleep') as sleep, self.assertRaises(BridgeDiagnostic) as caught:
            bridge.dispatch('plugins/load',{'path':'Test:\\plugin.xex','sha256':digest,'confirmed':True})
        self.assertEqual(caught.exception.code,'MODULE_LOAD_FAILED')
        self.assertEqual(bridge.calls.count('plugin-load'),1)
        self.assertEqual(bridge.calls.count('plugins'),6)
        self.assertEqual(sleep.call_count,4)

    def test_stream360_unload_requires_safe_signal_and_matching_console(self):
        self._enable_internal_unload()
        bridge=RuntimeConsole();self.addCleanup(bridge.test_workspace.cleanup);self.addCleanup(bridge.companion.reset)
        bridge.loaded.add('Xbox360Stream.xex')
        class Receiver:
            expected_ip='test-console'
            safe=False
            stopped=False
            def status(self):return {'safe_to_unload':self.safe}
            def stop(self):self.stopped=True
        bridge.stream360=Receiver()
        with self.assertRaisesRegex(ValueError,'SAFE_TO_UNLOAD'):
            bridge.dispatch('plugins/unload',{'name':'Xbox360Stream.xex','confirmed':True})
        bridge.stream360.safe=True
        self.assertEqual(bridge.dispatch('plugins/unload',{'name':'Xbox360Stream.xex','confirmed':True})['state'],'unloaded')
        self.assertTrue(bridge.stream360.stopped)

    def test_selected_build_mismatch_and_registry_failure_stay_ineligible(self):
        with patch('plugin_adapter.verify_digest',return_value={'status':'mismatch','discrepancies':['Different bytes']}):
            result=self.bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex','build_id':'expected'})
        self.assertEqual(result['review_status'],'mismatch')
        self.assertFalse(result['install_available'])
        with patch('plugin_adapter.verify_digest',side_effect=OSError()):
            result=self.bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})
        self.assertEqual(result['review_status'],'registry-error')
        self.assertFalse(result['runtime_available'])

    def test_reconnect_target_isolation_and_recovery_hold_apply_to_plugin_reads(self):
        self.bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})
        self.bridge.target='other'
        self.assertEqual(self.bridge.dispatch('plugins/library',{}),{'files':[]})
        self.bridge.recovery_hold={'code':'TRANSFER_SEND_FAILED'}
        count=len(self.bridge.calls)
        with self.assertRaises(ValueError):self.bridge.dispatch('plugins/inspect',{'path':'Test:\\plugin.xex'})
        self.assertEqual(len(self.bridge.calls),count)

