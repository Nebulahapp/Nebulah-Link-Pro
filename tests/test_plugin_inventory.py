"""Inventory is observation, not proof of plugin identity or code execution."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from server import Bridge
from repositories import Repositories

class InventoryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.store=Repositories(Path(tmp.name)/'repos.db')
        patched=patch('server.Repositories',return_value=self.store);patched.start();self.addCleanup(patched.stop)
        self.bridge=Bridge('unused');self.calls=[]
        self.bridge.adapter=lambda action: self.calls.append(action) or {'modules':[]}
    def test_disconnected_does_not_query_console_and_registration_does_not_load(self):
        self.store.register_plugin('Example','1','example/plugin')
        result=self.bridge.dispatch('plugins/list',{})
        self.assertEqual(result['console']['state'],'disconnected');self.assertEqual(self.calls,[])
        self.assertFalse(result['user'][0]['loaded']);self.assertEqual(result['user'][0]['state'],'registered-not-loaded')
    def test_modules_are_sorted_deduplicated_and_private_fields_excluded(self):
        self.bridge.target='ConsoleA'
        self.bridge.adapter=lambda action:{'modules':[{'name':'z.xex','secret':'excluded'},{'name':'A.xex'},{'name':'a.XEX'},{'name':'bad\nname'}]}
        result=self.bridge.dispatch('plugins/list',{})
        self.assertEqual(result['console']['state'],'partial')
        self.assertEqual(result['console']['received'],4);self.assertEqual(result['console']['rejected'],1)
        self.assertEqual([m['name'] for m in result['console']['items']],['A.xex','z.xex'])
        self.assertNotIn('secret',str(result));self.assertEqual(result['console']['items'][0]['plugin_classification'],'unverified')
    def test_empty_scan_and_malformed_scan_are_distinct(self):
        self.bridge.target='ConsoleA'
        self.assertEqual(self.bridge.dispatch('plugins/list',{})['console']['state'],'observed')
        for value in ({},{'modules':None},{'modules':'bad'}):
            self.bridge.adapter=lambda action:value
            self.assertEqual(self.bridge.dispatch('plugins/list',{})['console']['state'],'unavailable')
    def test_inventory_bounds(self):
        self.bridge.target='ConsoleA';self.bridge.adapter=lambda action:{'modules':[{'name':f'{i:04}.xex'} for i in range(513)]}
        result=self.bridge.dispatch('plugins/list',{})['console']
        self.assertEqual(result['state'],'partial');self.assertEqual(len(result['items']),512)
    def test_xbdm_source_and_adapter_partial_are_preserved(self):
        self.bridge.target='ConsoleA';self.bridge.adapter=lambda action:{'modules':[{'name':'a.xex'}],'source':'xbdm','state':'partial','rejected':2}
        result=self.bridge.dispatch('plugins/list',{})['console']
        self.assertEqual(result['state'],'partial');self.assertEqual(result['source'],'xbdm')
        self.assertEqual(result['received'],3);self.assertEqual(result['rejected'],2)
    def test_only_bridge_loaded_module_exposes_session_load_path(self):
        self.bridge.target='ConsoleA'
        self.bridge.plugin_managed['module.xex']={'path':'Usb0:\\Plugins\\Module.xex',
            'runtime_path':'Usb:\\Plugins\\Module.xex','sha256':'a'*64}
        self.bridge.adapter=lambda action:{'modules':[{'name':'Module.xex'},{'name':'Other.xex'}],
            'source':'xbdm','state':'observed'}
        items=self.bridge.dispatch('plugins/list',{})['console']['items']
        self.assertEqual(items[0]['bridge_load_path'],'Usb:\\Plugins\\Module.xex')
        self.assertEqual(items[0]['bridge_selected_path'],'Usb0:\\Plugins\\Module.xex')
        self.assertTrue(items[0]['managed_by_bridge'])
        self.assertIsNone(items[1]['bridge_load_path'])
        self.assertIsNone(items[1]['bridge_selected_path'])
        self.assertFalse(items[1]['managed_by_bridge'])
    def test_adapter_unavailable_never_becomes_observed_empty(self):
        self.bridge.target='ConsoleA';self.bridge.adapter=lambda action:{'modules':[],'source':'none','state':'unavailable'}
        result=self.bridge.dispatch('plugins/list',{})['console']
        self.assertEqual(result['state'],'unavailable');self.assertEqual(result['items'],[])

