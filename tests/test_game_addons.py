"""Installed extras are only folder observations, never activation evidence."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from server import validate_xex
import test_companion
from test_game_catalog import game_fixture


class GameAddons(unittest.TestCase):
    adapter = test_companion.CompanionTests.adapter

    def setUp(self):
        test_companion.CompanionTests.setUp(self)
        self.b.drives.append('Extra7:\\')
        self.value = validate_xex(game_fixture())
        self.game = 'Usb3:\\Games\\Example\\default.xex'
        self.title = self.value['metadata']['title_id']
        self.aurora = 'Extra7:\\Apps\\Aurora\\Aurora.xex'
        self.files = {
            self.game: game_fixture(), self.aurora: b'aurora',
            'Usb3:\\Games\\Example\\Mods\\vehicle.ff': b'mod',
            'Usb3:\\Games\\Example\\Mod Menus\\menu.gsc': b'menu',
            'Usb3:\\Games\\Example\\Trainer_Menu.xex': b'trainer',
            'Extra7:\\Apps\\Aurora\\User\\Trainers\\' + self.title + '\\Cheats\\trainer.xex': b'trainer',
            'Usb3:\\Content\\0000000000000000\\' + self.title + '\\000B0000\\TU00000001': b'update',
            'Extra7:\\JTAG\\' + self.title + '\\patch.bin': b'patch',
            'Extra7:\\JTAG\\DEADBEEF\\wrong.bin': b'wrong',
            'Usb3:\\Content\\0000000000000000\\DEADBEEF\\000B0000\\wrong': b'wrong',
        }
        self.c.store.record_files('ConsoleA', [(self.game, self.value['size']), (self.aurora, 6)])

    def test_inspected_title_finds_aurora_trainers_content_updates_and_game_mods(self):
        self.c.store.record_inspection('ConsoleA', self.game, self.value)
        result = self.b.dispatch('games/addons', {'path': self.game})
        self.assertEqual(result['title_id'], self.title)
        self.assertEqual({kind: len(entries) for kind, entries in result['items'].items()},
                         {'trainers': 2, 'title_updates': 1, 'mods': 2, 'mod_menus': 1})
        self.assertFalse(result['incomplete'])
        self.assertTrue(all('DEADBEEF' not in entry['path']
                            for entries in result['items'].values() for entry in entries))
        self.assertTrue(all(action == 'browse' for action, _ in self.calls))
        self.assertEqual(len(self.c.store.library('ConsoleA')['files']), 2)

    def test_uninspected_game_only_uses_its_own_folder_then_inspection_enables_id_matching(self):
        initial = self.b.dispatch('games/addons', {'path': self.game})
        self.assertIsNone(initial['title_id'])
        self.assertEqual(len(initial['items']['title_updates']), 0)
        self.assertEqual(len(initial['items']['trainers']), 1)
        self.c.store.record_inspection('ConsoleA', self.game, self.value)
        self.assertEqual(len(self.b.dispatch('games/addons', {'path': self.game})['items']['title_updates']), 1)

    def test_only_saved_game_launcher_can_request_extras(self):
        for request in ({'path': self.aurora}, {'path': 'Unknown:\\Games\\Other\\default.xex'},
                        {'path': self.game, 'title_id': self.title}):
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.b.dispatch('games/addons', request)
        self.b.target = 'OtherConsole'
        with self.assertRaises(ValueError):
            self.b.dispatch('games/addons', {'path': self.game})
        self.assertEqual(self.calls, [])

    def test_zero_title_id_never_matches_global_content_folders(self):
        self.c.store.record_inspection('ConsoleA', self.game,
                                       dict(self.value, metadata={**self.value['metadata'], 'title_id': '00000000'}))
        result = self.b.dispatch('games/addons', {'path': self.game})
        self.assertIsNone(result['title_id'])
        self.assertEqual(result['items']['title_updates'], [])
        self.assertEqual(len(result['items']['mods']), 1)

    def test_result_bounds_and_does_not_read_file_bytes(self):
        for index in range(160):
            self.files[f'Usb3:\\Games\\Example\\Mods\\mod{index:03}.ff'] = b'content'
        result = self.b.dispatch('games/addons', {'path': self.game})
        self.assertLessEqual(sum(len(entries) for entries in result['items'].values()), 120)
        self.assertTrue(result['incomplete'])
        self.assertLessEqual(result['folders_checked'], 48)
        self.assertTrue(all(action == 'browse' for action, _ in self.calls))

