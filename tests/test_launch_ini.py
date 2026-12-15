import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from server import Bridge
from launch_ini import discover, switch, read_dashlaunch_state, _parse, _render, plugins, preview_plugins, save_plugins


class MemorySocket:
    def __init__(self, words):
        self.responses = [b'201- connected\r\n']
        for word in words:
            self.responses.extend((b'203- binary response follows\r\n', b'\x00\x00' + word))
        self.pending = b''
        self.commands = []

    def __enter__(self): return self
    def __exit__(self, *_): pass
    def settimeout(self, *_): pass
    def sendall(self, data): self.commands.append(data)
    def recv(self, count):
        if not self.pending: self.pending = self.responses.pop(0)
        part, self.pending = self.pending[:count], self.pending[count:]
        return part


class LaunchIniTests(unittest.TestCase):
    def bridge(self):
        bridge = Bridge('unused')
        bridge.target = '192.168.1.50'
        bridge.drives = ['Usb0:\\', 'HDD:\\', 'Other:\\']
        calls = []
        active = {'index': 3}

        def adapter(action, **kwargs):
            calls.append((action, kwargs))
            if action == 'launch-ini-export': return {'address': '0x91F193C0', 'target': bridge.target}
            if action == 'browse': return {'files': [{'name': 'launch.ini', 'directory': False, 'size': 100}]}
            if action == 'launch-ini-hash': return {'sha256': 'a' * 64 if kwargs['path'].lower().startswith('usb') else 'b' * 64, 'size': 100}
            if action == 'launch-ini-apply':
                active['index'] = 0
                return {'requested': True}
            raise AssertionError(action)

        bridge.adapter = adapter
        return bridge, calls, active

    def test_reads_only_documented_dashlaunch_words(self):
        socket = MemorySocket((b'DL30', b'\x00\x03\x00\x15', b'\x00\x00\x00\x03'))
        with patch('launch_ini.socket.create_connection', return_value=socket):
            self.assertEqual(read_dashlaunch_state('192.168.1.50', 0x91F193C0), 3)
        self.assertEqual(len(socket.commands), 3)
        self.assertIn(b'length=0x00000004', socket.commands[0])
        self.assertTrue(all(command.startswith(b'getmemex ') for command in socket.commands))

    def test_active_verified_before_candidates_are_listed(self):
        bridge, calls, active = self.bridge()
        with patch('launch_ini.read_dashlaunch_state', side_effect=lambda *_: active['index']):
            state = discover(bridge)
        self.assertEqual(state['state'], 'verified')
        self.assertEqual(state['active_path'], 'HDD:\\launch.ini')
        self.assertEqual({item['path'] for item in state['candidates']}, {'Usb0:\\launch.ini', 'HDD:\\launch.ini'})
        self.assertFalse(any(action == 'browse' and args['path'] == 'Other:\\' for action, args in calls))

    def test_unverified_source_blocks_listing_and_switch(self):
        bridge, calls, _ = self.bridge()
        with patch('launch_ini.read_dashlaunch_state', side_effect=ValueError('Unknown DashLaunch version')):
            self.assertEqual(discover(bridge)['candidates'], [])
            with self.assertRaisesRegex(ValueError, 'No switch sent'):
                switch(bridge, {'path': 'Usb0:\\launch.ini', 'sha256': 'a' * 64, 'confirmed': True})
        self.assertFalse(any(action in ('browse', 'launch-ini-apply') for action, _ in calls))

    def test_switch_checks_measured_candidate_then_rechecks_active_source(self):
        bridge, calls, active = self.bridge()
        with patch('launch_ini.read_dashlaunch_state', side_effect=lambda *_: active['index']):
            with self.assertRaisesRegex(ValueError, 'changed'):
                switch(bridge, {'path': 'Usb0:\\launch.ini', 'sha256': 'c' * 64, 'confirmed': True})
            self.assertFalse(any(action == 'launch-ini-apply' for action, _ in calls))
            result = switch(bridge, {'path': 'Usb0:\\launch.ini', 'sha256': 'a' * 64, 'confirmed': True})
        self.assertEqual(result['active_path'], 'Usb0:\\launch.ini')
        self.assertEqual([args['device_path'] for action, args in calls if action == 'launch-ini-apply'], ['\\Device\\Mass0\\'])

    def test_plugin_rewrite_preserves_other_sections_and_comments(self):
        original = (b'[Paths]\r\ndefault = Hdd:\\Aurora\\default.xex\r\n'
                    b'[Plugins]\r\nplugin1 = Hdd:\\xbdm.xex ; keep\r\nplugin3 = Hdd:\\JRPC2.xex\r\n'
                    b'[Settings]\r\ncontpatch = true\r\n')
        lines, values, _, _ = _parse(original)
        self.assertEqual(values, ['Hdd:\\xbdm.xex', '', 'Hdd:\\JRPC2.xex', '', ''])
        updated = _render(original, ['Hdd:\\xbdm.xex', 'Hdd:\\RPC.xex', 'Hdd:\\JRPC2.xex', '', ''])
        self.assertIn(b'plugin1 = Hdd:\\xbdm.xex ; keep\r\n', updated)
        self.assertIn(b'plugin2 = Hdd:\\RPC.xex\r\n', updated)
        self.assertIn(b'[Settings]\r\ncontpatch = true\r\n', updated)
        self.assertEqual(_parse(updated)[1][1], 'Hdd:\\RPC.xex')
        with self.assertRaisesRegex(ValueError, 'repeats'):
            _parse(b'[Plugins]\nplugin1 = Hdd:\\a.xex\nplugin1 = Hdd:\\b.xex\n')

    def test_plugin_preview_and_single_use_save_verify_source_and_backup(self):
        import hashlib
        from types import SimpleNamespace
        from unittest.mock import patch
        original = b'[Plugins]\r\nplugin1 = Hdd:\\xbdm.xex\r\nplugin2 = \r\n'
        bridge = SimpleNamespace(target='192.168.1.50', drives=['Hdd:\\'], launch_ini_edit_hold=None)
        state = {'raw': original, 'writes': 0}
        def active(_):
            raw = state['raw']
            return {'path': 'Hdd:\\launch.ini', 'sha256': hashlib.sha256(raw).hexdigest()}, raw
        def adapter(action, **kwargs):
            if action == 'plugins': return {'state': 'observed', 'modules': [{'name': 'xbdm.xex'}]}
            if action == 'launch-ini-save':
                self.assertEqual(hashlib.sha256(state['raw']).hexdigest(), kwargs['expected_sha256'])
                state['raw'] = Path(kwargs['local']).read_bytes()
                state['writes'] += 1
                return {'state': 'saved', 'backup_path': 'Hdd:\\launch.ini.nebulah-test.bak'}
            raise AssertionError(action)
        bridge.adapter = adapter
        bridge.inspect = lambda path, allow_module: {'valid': True, 'plugin': True, 'hash': 'a'*64, 'size': 1024}
        with patch('launch_ini._active_bytes', side_effect=active), patch('launch_ini.verify_digest', return_value={'status': 'unknown'}):
            listing = plugins(bridge)
            self.assertEqual(listing['slots'][0]['module_observation'], 'name-observed')
            self.assertEqual(listing['slots'][1]['module_observation'], 'not-observed')
            preview = preview_plugins(bridge, {'slots': ['Hdd:\\xbdm.xex', 'Hdd:\\RPC.xex', '', '', '']})
            self.assertEqual(preview['changes'][0]['slot'], 2)
            self.assertEqual(state['writes'], 0)
            result = save_plugins(bridge, {'preview': preview['preview'], 'confirmed': True})
            self.assertEqual(result['state'], 'saved')
            self.assertEqual(state['writes'], 1)
            self.assertEqual(_parse(state['raw'])[1][1], 'Hdd:\\RPC.xex')
            with self.assertRaisesRegex(ValueError, 'expired'):
                save_plugins(bridge, {'preview': preview['preview'], 'confirmed': True})
            self.assertEqual(state['writes'], 1)

    def test_plugin_preview_rejects_unchecked_title_and_changed_source(self):
        import hashlib
        from types import SimpleNamespace
        from unittest.mock import patch
        raw = b'[Plugins]\nplugin1 = \n'
        bridge = SimpleNamespace(target='192.168.1.50', drives=['Hdd:\\'], launch_ini_edit_hold=None)
        state = {'raw': raw, 'writes': 0}
        def active(_):
            return {'path': 'Hdd:\\launch.ini', 'sha256': hashlib.sha256(state['raw']).hexdigest()}, state['raw']
        bridge.inspect = lambda *_args, **_kwargs: {'valid': True, 'plugin': False, 'hash': 'a'*64, 'size': 1024}
        bridge.adapter = lambda *_args, **_kwargs: state.__setitem__('writes', state['writes']+1)
        with patch('launch_ini._active_bytes', side_effect=active):
            with self.assertRaisesRegex(ValueError, 'DLL/plugin'):
                preview_plugins(bridge, {'slots': ['Hdd:\\game.xex', '', '', '', '']})
            self.assertEqual(state['writes'], 0)
            bridge.inspect = lambda *_args, **_kwargs: {'valid': True, 'plugin': True, 'hash': 'a'*64, 'size': 1024}
            with patch('launch_ini.verify_digest', return_value={'status': 'unknown'}):
                preview = preview_plugins(bridge, {'slots': ['Hdd:\\RPC.xex', '', '', '', '']})
            state['raw'] = b'[Plugins]\nplugin1 = Hdd:\\other.xex\n'
            with self.assertRaisesRegex(ValueError, 'changed'):
                save_plugins(bridge, {'preview': preview['preview'], 'confirmed': True})
            self.assertEqual(state['writes'], 0)


if __name__ == '__main__': unittest.main()

