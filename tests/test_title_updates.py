"""Only discovered packages can be structurally inspected for a saved game."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
import test_companion
from companion import CompanionError
from server import validate_xex
from test_game_catalog import game_fixture
from title_updates import parse_title_update_header


def package(title, media):
    data = bytearray(0x1800)
    data[:4] = b'LIVE'
    data[0x344:0x348] = (0x000B0000).to_bytes(4, 'big')
    data[0x354:0x358] = bytes.fromhex(media)
    data[0x358:0x35C] = (7).to_bytes(4, 'big')
    data[0x360:0x364] = bytes.fromhex(title)
    return bytes(data)


class TitleUpdateTests(unittest.TestCase):
    setUp = test_companion.CompanionTests.setUp
    adapter = test_companion.CompanionTests.adapter

    def test_measured_header_matches_game_media_without_compatibility_claim(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        measured = validate_xex(game_fixture())
        title = measured['metadata']['title_id']
        media = measured['metadata']['media_id']
        update = 'Usb3:\\Content\\0000000000000000\\' + title + '\\000B0000\\TU0001'
        self.files[game] = game_fixture()
        self.files[update] = package(title, media)
        self.c.store.record_inspection('ConsoleA', game, measured)
        result = self.b.dispatch('games/title-update', {'game_path': game, 'path': update})
        self.assertEqual(result['assessment'], 'matching-media-id')
        self.assertEqual(result['header']['content_type'], '000B0000')
        self.assertIn('unverified', result['note'])
        self.assertEqual([action for action, _ in self.calls if action != 'browse'],
                         ['file-info', 'download-file'])

    def test_wrong_media_and_non_update_header(self):
        self.assertRaises(ValueError, parse_title_update_header, b'XEX2')
        self.assertRaises(ValueError, parse_title_update_header, package('4541084C', '12345678')[:0x368])
        data = bytearray(package('4541084C', '12345678'))
        data[0x344:0x348] = (0x00007000).to_bytes(4, 'big')
        self.assertRaises(ValueError, parse_title_update_header, data)

    def test_package_and_title_names_are_display_text_only(self):
        data = bytearray(package('415608C3', '12345678'))
        for offset, name in ((0x411, 'Update 7'), (0x1691, 'Épisodes')):
            encoded = name.encode('utf-16-be')
            data[offset:offset + len(encoded)] = encoded
        result = parse_title_update_header(data)
        self.assertEqual((result['display_name'], result['title_name']), ('Update 7', 'Épisodes'))
        data[0x411:0x415] = '\nA'.encode('utf-16-be')
        self.assertIsNone(parse_title_update_header(data)['display_name'])
        self.assertEqual(parse_title_update_header(data)['title_id'], '415608C3')

    def test_mismatched_title_and_media_are_reported_without_activation(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        measured = validate_xex(game_fixture())
        title = measured['metadata']['title_id']
        update = 'Usb3:\\Content\\0000000000000000\\' + title + '\\000B0000\\TU0002'
        self.files[game] = game_fixture()
        self.c.store.record_inspection('ConsoleA', game, measured)
        self.files[update] = package(title, 'DEADBEEF')
        result = self.b.dispatch('games/title-update', {'game_path': game, 'path': update})
        self.assertEqual(result['assessment'], 'different-release')
        self.files[update] = package('FFFFFFFF', 'DEADBEEF')
        result = self.b.dispatch('games/title-update', {'game_path': game, 'path': update})
        self.assertEqual(result['assessment'], 'different-title')
        self.assertFalse(any(action.startswith('upload') or action == 'launch' for action, _ in self.calls))

    def test_arbitrary_console_path_is_refused_before_file_read(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        measured = validate_xex(game_fixture())
        self.c.store.record_inspection('ConsoleA', game, measured)
        with self.assertRaises(ValueError):
            self.b.dispatch('games/title-update', {'game_path': game,
                           'path': 'Usb3:\\private\\unrelated.bin'})
        self.assertTrue(all(action == 'browse' for action, _ in self.calls))

    def test_oversize_update_reports_limit_before_file_read(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        update = 'Usb3:\\Content\\0000000000000000\\4541084C\\000B0000\\TU0001'
        measured = validate_xex(game_fixture())
        self.c.store.record_inspection('ConsoleA', game, measured)
        discovered = {'title_id': measured['metadata']['title_id'],
                      'items': {'title_updates': [{'path': update, 'size': 128 * 1024 * 1024 + 1}]}}
        with patch('game_addons.discover_game_addons', return_value=discovered):
            with self.assertRaisesRegex(CompanionError, 'exceeds the 128 MiB inspection limit'):
                self.b.dispatch('games/title-update', {'game_path': game, 'path': update})
        self.assertFalse(any(action in ('file-info', 'download-file') for action, _ in self.calls))

    def test_86_mib_candidate_reaches_inspector(self):
        game = 'Usb3:\\Games\\Example\\default.xex'
        update = 'Usb3:\\Content\\0000000000000000\\4541084C\\000B0000\\TU0001'
        measured = validate_xex(game_fixture())
        self.c.store.record_inspection('ConsoleA', game, measured)
        size = 86 * 1024 * 1024
        discovered = {'title_id': measured['metadata']['title_id'],
                      'items': {'title_updates': [{'path': update, 'size': size}]}}
        with patch('game_addons.discover_game_addons', return_value=discovered), \
             patch('title_updates.inspect_title_update', return_value={'size': size}) as inspect:
            result = self.b.dispatch('games/title-update', {'game_path': game, 'path': update})
        self.assertEqual(result['size'], size)
        inspect.assert_called_once_with(self.b, update, size,
                                        measured['metadata']['title_id'],
                                        measured['metadata']['media_id'])

