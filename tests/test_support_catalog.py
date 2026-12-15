"""Stable, secret-free support codes for community bot integration."""
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from diagnostics import BridgeDiagnostic, ERRORS, support_catalog

class SupportCatalog(unittest.TestCase):
    def test_every_adapter_error_has_unique_short_code_and_action(self):
        catalog=support_catalog();self.assertTrue(set(ERRORS)<=set(catalog))
        codes=[r['support_code'] for r in catalog.values()];self.assertEqual(len(codes),len(set(codes)))
        for code,entry in catalog.items():
            self.assertRegex(entry['support_code'],r'^NB-[A-Z][0-9]{2}$')
            self.assertLess(len(entry['message']),100)
            self.assertTrue(entry['next_step']);self.assertIn(entry['support_code'],entry['bot_reply'])
    def test_unknown_error_does_not_echo_private_input(self):
        report=BridgeDiagnostic('SECRET_PAIRING_TOKEN',hresult='CPU_KEY_SECRET').payload()
        self.assertNotIn('SECRET',json.dumps(report))
        self.assertEqual(report['diagnostic']['support_code'],'NB-A04')
    def test_transfer_recovery_keeps_technical_code_and_hresult(self):
        report=BridgeDiagnostic('TRANSFER_CREATE_FAILED','transfer-create','x86','0x82DA0101').payload()
        self.assertEqual(report['diagnostic']['code'],'TRANSFER_CREATE_FAILED')
        self.assertEqual(report['diagnostic']['support_code'],'NB-T01')
        self.assertEqual(report['diagnostic']['hresult'],'0x82DA0101')
        self.assertNotIn('HRESULT',report['error'])

