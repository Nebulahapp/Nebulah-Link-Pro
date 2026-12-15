"""Read-only placement plans use saved games and current console listings."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
import test_companion


class ContentPlanTests(unittest.TestCase):
    setUp = test_companion.CompanionTests.setUp
    adapter = test_companion.CompanionTests.adapter

    def test_exact_destination_conflict_and_capacity_without_write(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        target = 'Usb3:\\Games\\Example\\Mods\\patch.gsc'
        self.files[game] = b'game'
        self.files[target] = b'old'
        self.c.store.record_files('ConsoleA', [(game, 4)])
        before = dict(self.files)
        result = self.b.dispatch('games/install-plan', {
            'game_path': game, 'kind': 'mods', 'name': 'patch.gsc', 'size': 17})
        self.assertEqual(result['destination'], target)
        self.assertTrue(result['folder_exists'])
        self.assertTrue(result['conflict'])
        self.assertEqual(result['free'], 400)
        self.assertEqual(self.files, before)
        self.assertEqual([action for action, _ in self.calls], ['browse', 'browse', 'capacity'])

    def test_missing_folder_and_insufficient_space(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        self.files[game] = b'game'
        self.c.store.record_files('ConsoleA', [(game, 4)])
        result = self.b.dispatch('games/install-plan', {
            'game_path': game, 'kind': 'trainers', 'name': 'trainer.xex', 'size': 401})
        self.assertFalse(result['folder_exists'])
        self.assertFalse(result['enough_space'])
        self.assertFalse(result['conflict'])

    def test_rejects_arbitrary_launcher_and_path_injection(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        self.files[game] = b'game'
        self.c.store.record_files('ConsoleA', [(game, 4)])
        for name in ('..\\other.xex', '..', 'patch.gsc ', 'C:patch'):
            with self.assertRaises(ValueError):
                self.b.dispatch('games/install-plan', {
                    'game_path': game, 'kind': 'mods', 'name': name, 'size': 10})
        with self.assertRaises(ValueError):
            self.b.dispatch('games/install-plan', {
                'game_path': 'Usb3:\\other.xex', 'kind': 'mods', 'name': 'patch.gsc', 'size': 10})
        self.assertFalse(any(action.startswith('upload') for action, _ in self.calls))

