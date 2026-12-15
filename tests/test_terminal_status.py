import contextlib
import io
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
import server


class TtyBuffer(io.StringIO):
    def isatty(self): return True


class TerminalStatusTests(unittest.TestCase):
    def setUp(self):
        server._terminal_last.clear()
        server._terminal_recent.clear()

    def test_status_never_prints_unapproved_route_or_error_text(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch('server.time.monotonic', return_value=100):
            server.terminal_status('REQUEST_FAILED', group='Hdd:\\private\\file.xex',
                                   code='SECRET_TOKEN_VALUE', stage='private-path', http=502,
                                   hresult='0x82DA0002', architecture='x86',phase='private-phase',
                                   module_status='SECRET_STATUS',path_mode='Hdd:\\private\\file.xex')
        text = output.getvalue()
        self.assertIn('REQUEST_FAILED group=other http=502 arch=x86 hresult=0x82DA0002', text)
        self.assertNotIn('private', text)
        self.assertNotIn('SECRET_TOKEN_VALUE', text)
        self.assertNotIn('SECRET_STATUS', text)

    def test_module_result_prints_only_allowlisted_diagnostic_fields(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output), patch('server.time.monotonic',return_value=100):
            server.terminal_status('REQUEST_FAILED',group='plugins',code='MODULE_LOAD_FAILED',
                                   stage='module',http=502,phase='module-result',
                                   module_status='0xC0000018',path_mode='verified-usb-alias')
        self.assertIn('phase=module-result path_mode=verified-usb-alias module_status=0xC0000018',output.getvalue())

    def test_each_confirmed_module_action_prints_a_bounded_name(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output), patch('server.time.monotonic',return_value=100):
            server.terminal_module_success('plugins/load',{'name':'Myten_VIP.xex','state':'loaded'})
            server.terminal_module_success('plugins/load',{'name':'Myten_VIP.xex','state':'loaded'})
            server.terminal_module_success('plugins/unload',{'name':'Myten_VIP.xex','state':'unloaded'})
            server.terminal_module_success('plugins/unload',{'name':'Myten_VIP.xex','state':'loaded'})
            server.terminal_module_success('plugins/load',{'name':'Hdd:\\private\\file.xex','state':'loaded'})
        lines=output.getvalue().splitlines()
        self.assertEqual(sum('MODULE_LOADED group=plugins module=Myten_VIP.xex' in line for line in lines),2)
        self.assertEqual(sum('MODULE_UNLOADED group=plugins module=Myten_VIP.xex' in line for line in lines),1)
        self.assertNotIn('private',output.getvalue())
        self.assertNotIn('Hdd:',output.getvalue())

    def test_inspection_removal_and_other_completed_actions_are_logged_without_request_data(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output), patch('server.time.monotonic',return_value=100):
            server.terminal_request_success('plugins/forget',{'removed':True,'path':'Hdd:\\secret.xex','sha256':'a'*64})
            server.terminal_request_success('plugins/forget',{'removed':True})
            server.terminal_request_success('console/notify',{'accepted':True,'message':'private text'})
            server.terminal_request_success('cpu-key/reveal',{'cpu_key':'private-key'})
        text=output.getvalue()
        self.assertEqual(text.count('REQUEST_SUCCEEDED group=plugins action=plugins/forget http=200'),2)
        self.assertIn('REQUEST_SUCCEEDED group=console action=console/notify http=200',text)
        for secret in ('Hdd:','secret.xex','a'*64,'private text','cpu-key','private-key'):
            self.assertNotIn(secret,text)

    def test_failure_names_only_allowlisted_action_and_frequent_success_is_condensed(self):
        output=io.StringIO()
        with contextlib.redirect_stdout(output), patch('server.time.monotonic',side_effect=[100,101,102,103]):
            server.terminal_status('REQUEST_FAILED',group='plugins',action='plugins/forget',code='VALIDATION',http=400)
            server.terminal_status('REQUEST_FAILED',group='plugins',action='plugins/forget/Hdd:\\secret',code='VALIDATION',http=400)
            server.terminal_request_success('stream360/frame',{'frame':'private'})
            server.terminal_request_success('stream360/frame',{'frame':'private'})
        text=output.getvalue()
        self.assertIn('REQUEST_FAILED group=plugins action=plugins/forget code=VALIDATION http=400',text)
        self.assertNotIn('Hdd:',text)
        self.assertEqual(text.count('REQUEST_SUCCEEDED group=stream360 action=stream360/frame http=200'),1)
        self.assertFalse(any('stream360/frame' in line for line in server._terminal_recent))

    def test_repeat_failure_is_bounded_and_heartbeat_keeps_recent_events(self):
        output = TtyBuffer()
        fake = SimpleNamespace(bridge=SimpleNamespace(active_adapter='console'),
                               server_address=('127.0.0.1', 8765),
                               browser_sessions=SimpleNamespace(sessions={'paired'}))
        with contextlib.redirect_stdout(output), patch('server.os.system') as clear, \
                patch('server.time.monotonic', side_effect=[100, 110, 170]):
            for _ in range(3):
                server.terminal_status('ADAPTER_FAILED', group='console', code='MODULE_RUNTIME_UNAVAILABLE', stage='module')
            server.render_heartbeat(fake, 7)
        clear.assert_called_once_with('cls' if os.name == 'nt' else 'clear')
        self.assertIn('heartbeat #7', output.getvalue())
        self.assertIn('repeats=1', output.getvalue())
        self.assertLessEqual(len(server._terminal_recent), 8)

    def test_heartbeat_numbers_advance_and_stop(self):
        fake = SimpleNamespace()
        stop = SimpleNamespace(wait=unittest.mock.Mock(side_effect=[False, False, True]))
        with patch('server.render_heartbeat') as render:
            server.bridge_heartbeat(fake, stop)
        self.assertEqual([call.args[1] for call in render.call_args_list], [1, 2])

    def test_heartbeat_survives_one_render_failure(self):
        fake = SimpleNamespace()
        stop = SimpleNamespace(wait=unittest.mock.Mock(side_effect=[False, False, True]))
        with patch('server.render_heartbeat', side_effect=[RuntimeError('fixture'), None]), \
             patch('server.record_bridge_uptime') as record:
            server.bridge_heartbeat(fake, stop)
        self.assertEqual(record.call_count, 2)

    def test_durable_uptime_records_only_lifecycle_fields(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder, \
                patch('server.BRIDGE_UPTIME_LOG', Path(folder)/'uptime.log'), \
                patch('server.time.monotonic', return_value=160):
            fake=SimpleNamespace(bridge_started=100)
            server.record_bridge_uptime(fake,'HEARTBEAT',2)
            recorded=(Path(folder)/'uptime.log').read_text(encoding='ascii')
        self.assertIn('event=HEARTBEAT',recorded)
        self.assertIn('uptime_s=60 heartbeat=2',recorded)
        self.assertNotIn('token=',recorded)


if __name__ == '__main__': unittest.main()

