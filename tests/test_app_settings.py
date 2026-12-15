"""PC settings preserve Neighborhood fallback and enforce the browser write lock."""
import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from app_settings import DEFAULTS, load, requires_write, save
from browser_sessions import BrowserSessions
from server import Bridge, Handler, HTTPServer


class AppSettingsTests(unittest.TestCase):
    def test_settings_roundtrip_and_invalid_values(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'app-settings.json'
            self.assertEqual(load(path), DEFAULTS)
            chosen = {'default_console_ip': '192.168.12.218', 'allow_writes': False}
            self.assertEqual(save(chosen, path), chosen)
            self.assertEqual(load(path), chosen)
            for invalid in ({**chosen, 'default_console_ip': '8.8.8.8'},
                            {**chosen, 'default_console_ip': '127.0.0.1'},
                            {**chosen, 'default_console_ip': 'bad/path'},
                            {**chosen, 'allow_writes': 'no'},
                            {**chosen, 'admin_control': True}):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    save(invalid, path)
            self.assertEqual(load(path), chosen)

    def test_upload_is_a_write_and_download_is_not(self):
        bridge = Mock(companion=None)
        self.assertTrue(requires_write('transfer/start', {'direction': 'upload'}, bridge))
        self.assertFalse(requires_write('transfer/start', {'direction': 'download'}, bridge))
        self.assertTrue(requires_write('launch', {}, bridge))
        self.assertTrue(requires_write('transfer/mkdir', {}, bridge))
        self.assertFalse(requires_write('cpu-key/reveal', {}, bridge))
        self.assertFalse(requires_write('stream360/stop', {}, bridge))
        bridge.companion = Mock(transfer={'direction': 'upload'})
        self.assertTrue(requires_write('transfer/finish', {}, bridge))

    def test_blank_target_uses_saved_ip_and_explicit_target_wins(self):
        bridge = Bridge('unused')
        bridge.adapter = lambda action: {'drives': [], 'storage': {'source': 'xdevkit', 'state': 'OK'}}
        with patch('app_settings.load', return_value={'default_console_ip': '192.168.12.218', 'allow_writes': True}):
            bridge.dispatch('connect', {'target': ''})
            self.assertEqual(bridge.target, '192.168.12.218')
            bridge.dispatch('connect', {'target': 'OtherConsole'})
            self.assertEqual(bridge.target, 'OtherConsole')

    def test_admin_only_overrides_pc_write_lock_for_current_bridge_session(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'app-settings.json'
            save({'default_console_ip': '', 'allow_writes': False}, path)
            server = HTTPServer(('127.0.0.1', 0), Handler)
            server.allowed_hosts = {f'127.0.0.1:{server.server_port}'}
            server.token = 'pc-token'
            server.bridge = Mock(target='192.168.12.218', companion=None)
            server.bridge.dispatch.return_value = {'accepted': True}
            server.browser_sessions = BrowserSessions()
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            def request(action, data, headers):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port)
                host = f'127.0.0.1:{server.server_port}'
                connection.request('POST', '/api/' + action, json.dumps(data),
                                   {'Host': host, 'Origin': 'http://' + host,
                                    'Content-Type': 'application/json', **headers})
                response = connection.getresponse()
                result = response.status, json.loads(response.read())
                connection.close()
                return result
            try:
                with patch('app_settings.load', side_effect=lambda: load(path)), \
                     patch('app_settings.save', side_effect=lambda data: save(data, path)):
                    pc = {'Authorization': 'Bearer pc-token'}
                    code, result = request('console/notify', {'message': 'test'}, pc)
                    self.assertEqual((code, result.get('permission_required')), (403, True))
                    server.bridge.dispatch.assert_not_called()
                    code, result = request('settings/admin', {'enabled': True}, pc)
                    self.assertEqual((code, result['admin_control']), (200, True))
                    code, _ = request('console/notify', {'message': 'test'}, pc)
                    self.assertEqual(code, 200)
                    server.bridge.dispatch.assert_called_once()
                    phone = server.browser_sessions.create()
                    cookie = {'Cookie': BrowserSessions.cookie(phone).split(';', 1)[0]}
                    with patch.object(Handler, 'local_client', return_value=False):
                        self.assertEqual(request('settings/admin', {'enabled': True}, cookie)[0], 403)
                        self.assertEqual(request('console/notify', {'message': 'test'}, cookie)[0], 403)
                        self.assertEqual(request('session/logout', {}, cookie)[0], 200)
                    self.assertTrue(server.admin_control)
                    self.assertEqual(request('settings/admin', {'enabled': False}, pc)[1]['admin_control'], False)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == '__main__':
    unittest.main()

