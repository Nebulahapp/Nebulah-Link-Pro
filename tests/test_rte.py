import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
import rte
import xbdm


MODULE = b'name="default_mp.xex" base=0x82000000 size=0x00001000 check=0x00000000\r\n'


class Stream:
    def __init__(self, owner, memory=b'XEX2'):
        self.queue = bytearray(b'201- connected\r\n')
        self.commands = []
        self.memory = memory
        self.owner = owner

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def settimeout(self, _):
        pass

    def sendall(self, command):
        self.commands.append(command)
        if command == b'modules\r\n':
            self.queue.extend(b'202- list\r\n' + MODULE + b'.\r\n')
        elif command.startswith(b'getmemex '):
            self.queue.extend(b'203- binary\r\n\x00\x00' + self.owner.memory)
        elif command.startswith(b'setmem '):
            self.owner.memory = bytes.fromhex(command.split(b'data=')[1].strip().decode('ascii'))
            self.queue.extend(b'200- written\r\n')
        else:
            raise AssertionError(command)

    def recv(self, count):
        result = self.queue[:count]
        del self.queue[:count]
        return bytes(result)


class Bridge:
    target = '192.168.1.5'

    def __init__(self):
        self.title = '415608C3'
        self.calls = 0
        self.drives = ['Hdd:\\']
        self.executable = r'Hdd:\Games\BO2\default_mp.xex'

    def status(self):
        self.calls += 1
        return {'current_title': {'title_id': self.title, 'executable': self.executable}}


class Rte(unittest.TestCase):
    def setUp(self):
        self.bridge = Bridge()
        self.bridge.rte_pokes = {}
        self.memory = b'XEX2'
        self.streams = []
        self.fields = {'title_id': '415608C3', 'executable': self.bridge.executable,
                       'module_base': '0x82000000', 'module_size': 4096, 'address': '0x82000000'}
        self.patcher = patch.object(xbdm.socket, 'create_connection', side_effect=self.connect)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def connect(self, address, timeout):
        self.assertEqual(address, (self.bridge.target, 730))
        self.assertEqual(timeout, 3)
        stream = Stream(self)
        self.streams.append(stream)
        return stream

    def test_status_identifies_running_title_module(self):
        result = rte.status(self.bridge, {})
        self.assertEqual(result['title_id'], '415608C3')
        self.assertEqual(result['module'], {'name': 'default_mp.xex', 'base': '0x82000000', 'size': 4096})
        self.assertEqual(result['read_lengths'], [4, 8, 16, 32])
        self.assertEqual(self.streams[0].commands, [b'modules\r\n'])

    def test_build_measures_running_title_file_without_claiming_loaded_bytes(self):
        inspected = []
        def inspect(path):
            inspected.append(path)
            return {'plugin': False, 'hash': 'a' * 64, 'size': 1234,
                    'metadata': {'title_id': '415608C3', 'media_id': '12345678',
                                 'version': '00010000', 'base_version': '00000000'}}
        self.bridge.inspect = inspect
        result = rte.build(self.bridge, {})
        self.assertEqual(inspected, [r'Hdd:\Games\BO2\default_mp.xex'])
        self.assertEqual(result['file']['sha256'], 'a' * 64)
        self.assertEqual(result['scope'], 'on-disk-xex-only')
        self.assertEqual(self.bridge.calls, 2)

        self.bridge.drives = ['Usb0:\\']
        with self.assertRaisesRegex(ValueError, 'Storage root has not been discovered'):
            rte.build(self.bridge, {})
        self.assertEqual(len(inspected), 1)

        self.bridge.drives = ['Hdd:\\']
        self.bridge.inspect = lambda path: {**inspect(path), 'metadata': {'title_id': '12345678'}}
        with self.assertRaisesRegex(ValueError, 'does not match'):
            rte.build(self.bridge, {})

    def test_build_rejects_title_change_during_inspection(self):
        def inspect(_):
            self.bridge.title = '12345678'
            return {'plugin': False, 'hash': 'a' * 64, 'size': 1234,
                    'metadata': {'title_id': '415608C3'}}
        self.bridge.inspect = inspect
        with self.assertRaisesRegex(ValueError, 'changed during file inspection'):
            rte.build(self.bridge, {})

    def test_build_maps_device_path_only_with_discovered_root_and_dashlaunch_version(self):
        self.bridge.executable = r'\Device\Mass0\Games\BO2\default_mp.xex'
        self.bridge.drives = ['USB0:\\']
        self.bridge.adapter = lambda action: {'target': self.bridge.target, 'address': '0x80001000'}
        inspected = []
        self.bridge.inspect = lambda path: inspected.append(path) or {
            'plugin': False, 'hash': 'a' * 64, 'size': 1234,
            'metadata': {'title_id': '415608C3', 'media_id': '12345678',
                         'version': '00010000', 'base_version': '00000000'}}
        with patch('launch_ini.read_dashlaunch_state', return_value=0) as version:
            result = rte.build(self.bridge, {})
        version.assert_called_once_with(self.bridge.target, 0x80001000)
        self.assertEqual(inspected, [r'USB0:\Games\BO2\default_mp.xex'])
        self.assertEqual(result['process_path'], self.bridge.executable)
        self.assertEqual(result['path_resolution'], 'dashlaunch-3.21-device-alias')
        self.assertEqual(result['scope'], 'on-disk-xex-only')

        self.bridge.drives = ['Hdd:\\']
        with patch('launch_ini.read_dashlaunch_state', return_value=0), self.assertRaisesRegex(ValueError, 'not discovered'):
            rte.build(self.bridge, {})
        self.bridge.drives = ['USB0:\\']
        with patch('launch_ini.read_dashlaunch_state', side_effect=ValueError('unsupported DashLaunch version')):
            with self.assertRaisesRegex(ValueError, 'unsupported DashLaunch version'):
                rte.build(self.bridge, {})
        self.bridge.executable = r'\Device\Mass0\..\default_mp.xex'
        with patch('launch_ini.read_dashlaunch_state', return_value=0), self.assertRaisesRegex(ValueError, 'Relative path'):
            rte.build(self.bridge, {})
        self.bridge.executable = r'\Device\Unknown\default_mp.xex'
        with self.assertRaisesRegex(ValueError, 'no supported'):
            rte.build(self.bridge, {})
        self.assertEqual(len(inspected), 1)

    def test_read_is_bounded_to_title_module_and_rechecks_title(self):
        data = self.fields | {'length': 4}
        result = rte.read(self.bridge, data)
        self.assertEqual(result['hex'], '58455832')
        self.assertEqual(self.bridge.calls, 2)
        self.assertEqual(len(self.streams), 3)
        self.assertEqual(self.streams[1].commands, [b'getmemex addr=0x82000000 length=0x00000004\r\n'])
        for bad in ({**data, 'address': '0x81FFFFFC'}, {**data, 'address': '0x82001000'},
                    {**data, 'address': '0x82000001'}, {**data, 'length': 64},
                    {**data, 'title_id': '00000000'}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rte.read(self.bridge, bad)

    def test_changed_title_never_returns_bytes(self):
        data = self.fields | {'length': 4}
        original = self.bridge.status
        def changed():
            result = original()
            if self.bridge.calls == 2:
                result['current_title']['title_id'] = '12345678'
            return result
        self.bridge.status = changed
        with self.assertRaisesRegex(ValueError, 'changed during the read'):
            rte.read(self.bridge, data)

    def test_changed_executable_path_never_returns_bytes_or_writes(self):
        fields = self.fields
        original = self.bridge.status
        def changed():
            result = original()
            if self.bridge.calls == 2:
                result['current_title']['executable'] = r'Usb0:\Games\BO2\default_mp.xex'
            return result
        self.bridge.status = changed
        with self.assertRaisesRegex(ValueError, 'changed during the read'):
            rte.read(self.bridge, fields | {'length': 4})
        self.bridge.status = original
        preview = rte.preview_poke(self.bridge, fields | {'expected': '58455832', 'replacement': '60000000'})
        self.bridge.executable = r'Usb0:\Games\BO2\default_mp.xex'
        with self.assertRaisesRegex(ValueError, 'running title changed'):
            rte.apply_poke(self.bridge, {'ticket': preview['ticket'], 'confirmed': True})
        self.assertFalse(any(c.startswith(b'setmem ') for s in self.streams for c in s.commands))

    def test_no_title_or_ambiguous_module_fails_closed(self):
        self.bridge.title = '00000000'
        with self.assertRaisesRegex(ValueError, 'Start a game'):
            rte.status(self.bridge, {})
        self.assertEqual(self.streams, [])
        self.bridge.title = '415608C3'
        with patch.object(rte, '_module', side_effect=ValueError('ambiguous')):
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                rte.status(self.bridge, {})

    def test_poke_rechecks_and_verifies_exact_four_bytes(self):
        fields = self.fields
        preview = rte.preview_poke(self.bridge, fields | {'expected': '58455832', 'replacement': '60000000'})
        self.assertEqual(preview['expected'], '58455832')
        self.assertEqual(self.memory, b'XEX2')
        result = rte.apply_poke(self.bridge, {'ticket': preview['ticket'], 'confirmed': True})
        self.assertEqual(result['state'], 'verified')
        self.assertEqual(self.memory, bytes.fromhex('60000000'))
        self.assertEqual([s.commands for s in self.streams if any(b'setmem ' in c for c in s.commands)],
                         [[b'setmem addr=0x82000000 data=60000000\r\n']])
        with self.assertRaisesRegex(ValueError, 'expired'):
            rte.apply_poke(self.bridge, {'ticket': preview['ticket'], 'confirmed': True})
        restored = rte.apply_poke(self.bridge, {'ticket': result['rollback_ticket'], 'confirmed': True})
        self.assertEqual(restored['after'], '58455832')
        self.assertNotIn('rollback_ticket', restored)
        self.assertEqual(self.memory, b'XEX2')
        with self.assertRaisesRegex(ValueError, 'expired'):
            rte.apply_poke(self.bridge, {'ticket': result['rollback_ticket'], 'confirmed': True})

    def test_uncertain_poke_marks_production_bridge_for_recovery(self):
        events=[]
        self.bridge.require_recovery=lambda error: events.append(error.code)
        preview = rte.preview_poke(self.bridge, self.fields | {'expected': '58455832', 'replacement': '60000000'})
        original_sendall = Stream.sendall
        def fail_after_attempt(stream, command):
            if command.startswith(b'setmem '):
                raise OSError('fixture')
            return original_sendall(stream, command)
        with patch.object(Stream, 'sendall', fail_after_attempt):
            with self.assertRaisesRegex(ValueError, 'uncertain'):
                rte.apply_poke(self.bridge, {'ticket': preview['ticket'], 'confirmed': True})
        self.assertEqual(events, ['ADAPTER_OPERATION_FAILED'])

    def test_poke_refuses_changed_bytes_and_wrong_title(self):
        fields = self.fields
        with self.assertRaisesRegex(ValueError, 'changed since the last read'):
            rte.preview_poke(self.bridge, fields | {'expected': '00000000', 'replacement': '60000000'})
        preview = rte.preview_poke(self.bridge, fields | {'expected': '58455832', 'replacement': '60000000'})
        self.memory = b'ABCD'
        with self.assertRaisesRegex(ValueError, 'Nothing was written'):
            rte.apply_poke(self.bridge, {'ticket': preview['ticket'], 'confirmed': True})
        self.assertFalse(any(c.startswith(b'setmem ') for s in self.streams for c in s.commands))
        self.memory = b'XEX2'
        preview = rte.preview_poke(self.bridge, fields | {'expected': '58455832', 'replacement': '60000000'})
        self.bridge.title = '12345678'
        with self.assertRaisesRegex(ValueError, 'changed'):
            rte.apply_poke(self.bridge, {'ticket': preview['ticket'], 'confirmed': True})
        self.assertFalse(any(c.startswith(b'setmem ') for s in self.streams for c in s.commands))

    def test_dashboard_poke_is_rejected_before_memory_read(self):
        fields = {'title_id': 'FFFE07D1', 'executable': 'dash.xex', 'module_base': '0x92000000',
                  'module_size': 4096, 'address': '0x92000000',
                  'expected': '58455832', 'replacement': '60000000'}
        with self.assertRaisesRegex(ValueError, 'Dashboard memory'):
            rte.preview_poke(self.bridge, fields)
        self.assertEqual(self.streams, [])

