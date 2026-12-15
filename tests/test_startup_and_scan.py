"""Startup boundary and scanner batching tests; never touch a real console."""
import sys
import tempfile
import unittest
import contextlib
import uuid
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from companion import Workspace, Companion
from server import Bridge, main, bridge_instance

class ScanBatching(unittest.TestCase):
    def test_folder_uses_one_transaction_and_snapshot_for_many_xex_files(self):
        with tempfile.TemporaryDirectory() as d:
            b=Bridge('fixture');b.target='one';b.drives=['Usb3:\\']
            c=Companion(b,Path(d)/'workspace.db');b.companion=c
            b._adapter=Mock(return_value={'files':[{'name':f'game{i}.xex','size':8,'directory':False} for i in range(100)]})
            with patch.object(c.store,'sync_game_data',wraps=c.store.sync_game_data) as sync,patch.object(c.store,'db',wraps=c.store.db) as db:
                job=c.dispatch('scan/start',{'path':'Usb3:\\'})
                result=c.dispatch('scan/step',{'id':job['id']})
                self.assertEqual(result['found'],100);self.assertEqual(result['state'],'completed')
                self.assertEqual(sync.call_count,1);self.assertEqual(db.call_count,1)
            self.assertEqual(len(c.store.list('library','one')),100)
            self.assertEqual(b._adapter.call_count,1)
    def test_empty_batch_does_no_database_or_export_work(self):
        with tempfile.TemporaryDirectory() as d:
            store=Workspace(Path(d)/'workspace.db')
            with patch.object(store,'db') as db,patch.object(store,'sync_game_data') as sync:
                store.record_files('one',[]);db.assert_not_called();sync.assert_not_called()
    def test_batch_preserves_limit_and_console_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            store=Workspace(Path(d)/'workspace.db')
            store.record_file('two','Usb3:\\keep.xex',5)
            store.record_files('one',[(f'Usb3:\\file{i}.xex',i) for i in range(2001)])
            self.assertEqual(len(store.list('library','one')),2000)
            self.assertEqual(store.list('library','two')[0]['path'],'Usb3:\\keep.xex')

class StartupBrowser(unittest.TestCase):
    def setUp(self):
        self.uptime_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.uptime_dir.cleanup)
        uptime_log = patch('server.BRIDGE_UPTIME_LOG', Path(self.uptime_dir.name)/'uptime.log')
        uptime_log.start()
        self.addCleanup(uptime_log.stop)

    @unittest.skipUnless(sys.platform=='win32','Windows named mutex')
    def test_instance_lock_rejects_second_bridge_across_hosts_and_ports(self):
        name='Local\\NebulahLinkBridgeTest'+uuid.uuid4().hex
        with bridge_instance(name) as first:
            with bridge_instance(name) as second:
                self.assertTrue(first)
                self.assertFalse(second)
        with bridge_instance(name) as restarted:self.assertTrue(restarted)

    def test_running_bridge_prints_error_before_binding_or_opening_browser(self):
        with patch('sys.argv',['server.py','--host','192.168.12.158','--port','8766','--open-browser']), \
                patch('server.bridge_instance',return_value=contextlib.nullcontext(False)), \
                patch('server.HTTPServer') as listener,patch('server.webbrowser.open') as browser, \
                patch('server.Bridge') as bridge,patch('server.terminal_status') as status:
            with self.assertRaises(SystemExit) as error:main()
        self.assertEqual(error.exception.code,17)
        status.assert_called_once_with('FATAL',code='BRIDGE_ALREADY_RUNNING')
        listener.assert_not_called();browser.assert_not_called();bridge.assert_not_called()

    def test_non_windows_bridge_reports_platform_limit_without_running_shell(self):
        b=Bridge(None, platform_supported=False)
        with self.assertRaises(Exception) as error:
            b._adapter('status')
        self.assertEqual(error.exception.code,'PLATFORM_UNSUPPORTED')

    def test_port_conflict_never_opens_browser_or_creates_console(self):
        with patch('sys.argv',['server.py','--open-browser']),patch('server.bridge_instance',return_value=contextlib.nullcontext(True)),patch('server.HTTPServer',side_effect=OSError()),patch('server.webbrowser.open') as browser,patch('server.Bridge') as bridge:
            with self.assertRaises(SystemExit) as error:main()
            self.assertEqual(error.exception.code,18);browser.assert_not_called();bridge.assert_not_called()
    def test_browser_opens_only_after_binding_without_pairing_token_in_url(self):
        http=Mock();http.serve_forever.side_effect=KeyboardInterrupt
        with patch('sys.argv',['server.py','--open-browser']),patch('server.bridge_instance',return_value=contextlib.nullcontext(True)),patch('server.HTTPServer',return_value=http),patch('server.webbrowser.open') as browser,patch('server.startup_summary',return_value='fixture'),patch('builtins.print'),patch('server.Bridge') as bridge:
            main();browser.assert_called_once()
            self.assertTrue(browser.call_args.args[0].startswith('http://127.0.0.1:8765/#pair='))
            self.assertNotIn(http.token,browser.call_args.args[0])
            bridge.return_value.adapter.assert_not_called();http.server_close.assert_called_once()
    def test_direct_server_start_remains_headless(self):
        http=Mock();http.serve_forever.side_effect=KeyboardInterrupt
        with patch('sys.argv',['server.py']),patch('server.bridge_instance',return_value=contextlib.nullcontext(True)),patch('server.HTTPServer',return_value=http),patch('server.webbrowser.open') as browser,patch('builtins.print'):
            main();browser.assert_not_called()

    def test_private_phone_bind_allows_only_selected_host_and_uses_it_for_browser(self):
        http=Mock();loopback=Mock()
        address='192.168.12.158'
        with patch('sys.argv',['server.py','--host',address,'--open-browser']),patch('server.bridge_instance',return_value=contextlib.nullcontext(True)),patch('server.HTTPServer',side_effect=[http,loopback]) as listener,patch('server.selectors.DefaultSelector') as selector,patch('server.webbrowser.open') as browser,patch('server.startup_summary',return_value='fixture'),patch('builtins.print'),patch('server.Bridge'):
            selector.return_value.__enter__.return_value.select.side_effect=KeyboardInterrupt
            loopback.server_address=('127.0.0.1',8765)
            main()
        self.assertEqual(listener.call_count,2)
        self.assertEqual(listener.call_args_list[0].args,((address,8765),__import__('server').Handler))
        self.assertEqual(listener.call_args_list[1].args,(('127.0.0.1',8765),__import__('server').Handler))
        self.assertEqual(http.allowed_hosts,{address+':8765'})
        self.assertEqual(loopback.allowed_hosts,{'127.0.0.1:8765','localhost:8765'})
        self.assertIs(loopback.bridge,http.bridge)
        self.assertIs(loopback.browser_sessions,http.browser_sessions)
        self.assertEqual(loopback.phone_url,'http://'+address+':8765/')
        self.assertTrue(browser.call_args.args[0].startswith('http://127.0.0.1:8765/#pair='))
        self.assertNotIn('0.0.0.0',browser.call_args.args[0])
        http.server_close.assert_called_once();loopback.server_close.assert_called_once()

    def test_private_phone_start_refuses_loopback_port_conflict(self):
        http=Mock()
        with patch('sys.argv',['server.py','--host','192.168.12.158']),patch('server.bridge_instance',return_value=contextlib.nullcontext(True)),patch('server.HTTPServer',side_effect=[http,OSError()]),patch('server.Bridge') as bridge:
            with self.assertRaises(SystemExit) as error:main()
        self.assertEqual(error.exception.code,18)
        http.server_close.assert_called_once()
        bridge.assert_not_called()

    def test_public_or_wildcard_phone_bind_is_refused(self):
        for address in ('0.0.0.0','8.8.8.8'):
            with self.subTest(address=address),patch('sys.argv',['server.py','--host',address]),patch('server.HTTPServer') as listener:
                with self.assertRaises(SystemExit):main()
                listener.assert_not_called()

