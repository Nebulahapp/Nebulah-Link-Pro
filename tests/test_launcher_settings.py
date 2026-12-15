"""Windows launcher preferences stay local, narrow, and PC-controlled."""
import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from browser_sessions import BrowserSessions
from launcher_settings import DEFAULTS, load, save
from server import Handler, HTTPServer


class LauncherSettingsTests(unittest.TestCase):
    def test_first_run_defaults_and_saved_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'launcher-settings.json'
            self.assertEqual(load(path), DEFAULTS)
            self.assertTrue(load(path)['phone_access'])
            save({**DEFAULTS, 'phone_access': False}, path)
            self.assertFalse(load(path)['phone_access'])
            selected = {**DEFAULTS, 'browser': 'chrome', 'open_browser': False}
            self.assertEqual(save(selected, path), selected)
            self.assertEqual(load(path), selected)
            self.assertEqual(json.loads(path.read_text())['schema'], 1)

    def test_old_settings_file_gets_new_rpc_default(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'launcher-settings.json'
            path.write_text('{"schema":1,"phone_access":true,"browser":"default","open_browser":true}')
            self.assertTrue(load(path)['rpc_on_startup'])

    def test_invalid_settings_never_replace_saved_choice(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'launcher-settings.json'
            save(DEFAULTS, path)
            for invalid in ({'phone_access': 'yes', 'browser': 'chrome', 'open_browser': True},
                            {'phone_access': True, 'browser': 'edge', 'open_browser': True},
                            {**DEFAULTS, 'host': '0.0.0.0'}):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    save(invalid, path)
            self.assertEqual(load(path), DEFAULTS)
            path.write_text('{"schema":true,"phone_access":false,"browser":"default","open_browser":true}')
            with self.assertRaises(ValueError):load(path)

    def test_paired_pc_can_save_while_phone_cannot(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'launcher-settings.json'
            server = HTTPServer(('127.0.0.1', 0), Handler)
            server.allowed_hosts = {f'127.0.0.1:{server.server_port}'}
            server.token = 'pc-token'
            server.bridge = Mock(target=None)
            server.browser_sessions = BrowserSessions()
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                selected = {**DEFAULTS, 'browser': 'chrome', 'open_browser': True}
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
                with patch('launcher_settings.load', side_effect=lambda: load(path)), \
                     patch('launcher_settings.save', side_effect=lambda data: save(data, path)):
                    code, result = request('launcher/save', selected,
                                           {'Authorization': 'Bearer pc-token'})
                    self.assertEqual(code, 200)
                    self.assertEqual(result, selected)
                    key = server.browser_sessions.create()
                    cookie = BrowserSessions.cookie(key).split(';', 1)[0]
                    with patch.object(Handler, 'local_client', return_value=False):
                        code, _ = request('launcher/save', DEFAULTS, {'Cookie': cookie})
                    self.assertEqual(code, 403)
                    self.assertEqual(load(path), selected)
                    waiting = server.browser_sessions.create(waiting=True)
                    code, result = request('launcher/settings', {},
                                           {'Cookie': BrowserSessions.cookie(waiting).split(';', 1)[0]})
                    self.assertEqual(code, 200)
                    self.assertEqual(result, selected)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == '__main__':
    unittest.main()

