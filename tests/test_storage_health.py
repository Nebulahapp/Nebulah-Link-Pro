"""Storage comparison keeps unavailable observations and makes no file changes."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
import test_companion


class StorageHealthTests(unittest.TestCase):
    setUp = test_companion.CompanionTests.setUp
    adapter = test_companion.CompanionTests.adapter

    def test_missing_root_retains_saved_records_and_exact_xex_comparison(self):
        left = 'Usb3:\\Games\\One\\default.xex'
        right = 'Extra7:\\Games\\One\\default.xex'
        digest = 'a' * 64
        self.c.store.record_files('ConsoleA', [(left, 42), (right, 42)])
        with self.c.store.db() as db:
            for path in (left, right):
                db.execute('INSERT INTO library_inspections VALUES(?,?,?,?)',
                           ('consolea', path, 42, '{"sha256":"' + digest + '","size":42,"plugin":false}'))
        result = self.b.dispatch('storage/health', {})
        self.assertEqual([(x['root'], x['state']) for x in result['roots']],
                         [('Extra7:\\', 'unavailable'), ('Usb3:\\', 'available')])
        self.assertEqual(result['matching_xex'][0]['paths'], [right, left])
        self.assertTrue(all(action == 'browse' for action, _ in self.calls))
        self.assertEqual(len(self.c.store.library('ConsoleA')['files']), 2)

    def test_unmeasured_equal_sizes_do_not_claim_duplicates(self):
        self.c.store.record_files('ConsoleA', [
            ('Usb3:\\Games\\A\\default.xex', 42),
            ('Other:\\Games\\A\\default.xex', 42)])
        self.assertEqual(self.b.dispatch('storage/health', {})['matching_xex'], [])
        with self.assertRaises(ValueError):
            self.b.dispatch('storage/health', {'root': 'Usb3:\\'})

