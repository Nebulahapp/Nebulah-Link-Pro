import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from usb_inventory import inventory


class UsbInventoryTests(unittest.TestCase):
    def test_allowlisted_read_only_inventory(self):
        row = {'number': 2, 'model': 'USB disk', 'bytes': 1000000, 'partition_style': 'GPT',
               'operational_status': 'Online', 'system': False, 'boot': False, 'read_only': False,
               'serial_number': 'must-not-leak',
               'volumes': [{'letter': 'E', 'label': 'Games', 'filesystem': 'NTFS', 'bytes': 900000,
                            'free_bytes': 100000, 'health': 'Healthy', 'private': 'must-not-leak'}]}
        calls = []
        def run(args, **kwargs):
            calls.append((args, kwargs))
            return subprocess.CompletedProcess(args, 0, json.dumps([row]).encode(), b'')
        result = inventory({}, runner=run)
        self.assertEqual(result['disks'][0]['volumes'][0]['letter'], 'E:')
        self.assertNotIn('must-not-leak', str(result))
        self.assertIn('-File', calls[0][0])
        self.assertEqual(calls[0][1]['timeout'], 15)

    def test_rejects_malformed_or_failed_probe(self):
        for code, output in ((1, b''), (0, b'broken'), (0, b'[{"number": 2, "bytes": -1}]')):
            with self.subTest(code=code, output=output), self.assertRaises(ValueError):
                inventory({}, runner=lambda args, **kw: subprocess.CompletedProcess(args, code, output, b''))

