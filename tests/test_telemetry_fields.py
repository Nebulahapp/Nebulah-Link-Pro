import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from server import sanitize_telemetry


class TelemetryFields(unittest.TestCase):
    def test_diagnostics_and_board_are_allowlisted(self):
        result = sanitize_telemetry({'motherboard': 'trinity', 'telemetry_fields': {
            'cpu': {'state': 'INVALID_RESPONSE', 'source': 'jrpc', 'raw': 'private'},
            'gpu': {'state': 'private', 'source': 'private'},
            'serial': {'state': 'private'}}})
        self.assertEqual(result['motherboard'], 'Trinity')
        self.assertEqual(result['telemetry_fields']['cpu'], {'state': 'INVALID_RESPONSE', 'source': 'jrpc'})
        self.assertEqual(result['telemetry_fields']['gpu'], {'state': 'UNAVAILABLE', 'source': 'none'})
        self.assertNotIn('private', json.dumps(result))
        self.assertNotIn('serial', result['telemetry_fields'])

    def test_malformed_fields(self):
        for value in (None, [], 'private', {'cpu': []}, {'cpu': {'state': {}, 'source': []}}):
            result = sanitize_telemetry({'motherboard': value, 'telemetry_fields': value})
            self.assertEqual(result['motherboard'], 'Unavailable')
            self.assertEqual(len(result['telemetry_fields']), 9)

    def test_plugin_support_is_not_raw_module_inventory(self):
        result = sanitize_telemetry({'plugin_support': {'observed': ['xrpc.xex', 'rpc.xex', 'jrpc2.xex', 'private.xex'], 'module_scan': 'ok', 'jrpc': 'rejected'}})
        self.assertEqual(result['plugin_support'], {'observed': ['jrpc2.xex', 'rpc.xex', 'xrpc.xex'], 'module_scan': 'ok', 'jrpc': 'rejected'})
        self.assertNotIn('private', json.dumps(result))
        for value in (None, [], 'private', {'observed': 'xrpc.xex', 'jrpc': {}, 'module_scan': []}):
            self.assertEqual(sanitize_telemetry({'plugin_support': value})['plugin_support']['observed'], [])

