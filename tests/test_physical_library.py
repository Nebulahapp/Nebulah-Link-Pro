"""Physical library regression fixtures; no console or online service is used."""
import tempfile
import unittest
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from companion import Workspace
from server import validate_xex
from test_game_catalog import game_fixture


class PhysicalLibrary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Workspace(Path(self.tmp.name) / 'workspace.db')
        self.value = validate_xex(game_fixture())

    def record(self, *paths):
        self.store.record_files('console', [(path, self.value['size']) for path in paths])

    def items(self):
        return self.store.library('console')['items']

    def test_existing_noisy_inventory_becomes_one_physical_install_without_reads_or_deletion(self):
        primary = 'DriveA:\\Games\\Example\\default.xex'
        self.record(primary, 'DriveA:\\Games\\Example\\default_mp.xex',
                    'DriveA:\\Games\\Example\\helper.xex',
                    'DriveA:\\Games\\Example\\backup\\default.xex',
                    'DriveA:\\Games\\Example\\tools\\default.xex',
                    'DriveA:\\Games\\Example\\data\\worker.xex',
                    'DriveA:\\$SystemUpdate\\default.xex')
        result = self.store.library('console')
        self.assertEqual(len(result['items']), 1)
        self.assertEqual(result['items'][0]['paths'], [primary])
        self.assertEqual(result['items'][0]['name'], 'Example')
        self.assertEqual(result['items'][0]['categories'], ['games'])
        self.assertEqual(len(result['files']), 7)
        self.assertTrue(all(file['inspection'] is None for file in result['files']))

    def test_distinct_installs_with_same_community_title_keep_folder_hint(self):
        episodes = 'DriveA:\\Games\\GTA 4 Episodes from Liberty City\\default.xex'
        original = 'DriveA:\\Games\\GTA IV\\default.xex'
        self.record(episodes, original)
        self.store.record_inspection('console', episodes, self.value)
        changed = validate_xex(game_fixture()[:-1] + b'X')
        self.store.record_inspection('console', original, changed)
        with self.store.db() as db:
            db.execute('INSERT INTO titles VALUES(?,?,?)',
                       ('415608C3', json.dumps({'title':'GTA IV'}), 1))
        items = {item['install_path']:item for item in self.items()}
        self.assertEqual(len(items), 2)
        self.assertEqual(items[episodes.rsplit('\\',1)[0]]['location_hint'], 'GTA 4 Episodes from Liberty City')
        self.assertNotIn('location_hint', items[original.rsplit('\\',1)[0]])
        self.store.label_file('console', episodes, {'name':'My Episodes','category':'games'})
        self.assertTrue(all('location_hint' not in item for item in self.items()))

    def test_same_title_and_folder_on_two_roots_gets_root_hints(self):
        first = 'DriveA:\\Games\\GTA IV\\default.xex'
        second = 'DriveB:\\Games\\GTA IV\\default.xex'
        self.record(first, second)
        self.store.record_inspection('console', first, self.value)
        hints = {item['paths'][0]:item.get('location_hint') for item in self.items()}
        self.assertEqual(hints, {first:None, second:'DriveB:'})

    def test_prune_uninspected_games_is_scoped_and_preserves_validated_and_homebrew(self):
        unread='DriveA:\\Games\\Unread\\default.xex'
        validated='DriveA:\\Games\\Validated\\default.xex'
        other='DriveB:\\Games\\Other\\default.xex'
        homebrew='DriveA:\\Homebrew\\Tool\\default.xex'
        self.record(unread,other,homebrew)
        self.store.record_inspection('console',validated,self.value)
        self.store.label_file('console',unread,{'name':'My unread game','category':'games','favorite':True})
        self.assertEqual(self.store.prune_uninspected_games('console','DriveA:\\'),{'count':1})
        self.assertEqual(len(self.store.library('console')['files']),4)
        self.assertEqual(self.store.prune_uninspected_games('console','DriveA:\\',True),{'removed':1})
        self.assertEqual({item['path'] for item in self.store.library('console')['files']},{validated,other,homebrew})
        self.assertEqual(self.store.prune_uninspected_games('console',confirmed=True),{'removed':1})
        self.assertEqual({item['path'] for item in self.store.library('console')['files']},{validated,homebrew})
        with self.store.db() as db:
            self.assertIsNone(db.execute('SELECT 1 FROM library_labels WHERE path=?',(unread,)).fetchone())

    def test_standalone_homebrew_and_confirmed_plugins_are_individual_items(self):
        homebrew = 'DriveA:\\Homebrew\\Aurora\\Aurora.xex'
        plugin = 'DriveA:\\Plugins\\ExamplePlugin.xex'
        self.record(homebrew, 'DriveA:\\Plugins\\unknown.xex')
        self.store.record_inspection('console', plugin, dict(self.value, plugin=True))
        items = self.items()
        self.assertEqual(len(items), 2)
        by_kind = {item['kind']: item for item in items}
        self.assertEqual(by_kind['installation']['paths'], [homebrew])
        self.assertEqual(by_kind['installation']['categories'], ['homebrew'])
        self.assertEqual(by_kind['plugin']['name'], 'ExamplePlugin')
        self.assertEqual(by_kind['plugin']['paths'], [plugin])
        self.assertIsNone(by_kind['plugin']['cover_title_id'])

    def test_ambiguous_nonstandard_launchers_need_explicit_selection(self):
        first, second = 'DriveA:\\Apps\\Tool\\one.xex', 'DriveA:\\Apps\\Tool\\two.xex'
        self.record(first, second)
        self.assertEqual(self.items(), [])
        self.store.label_file('console', second, {'category': 'apps', 'name': 'My tool'})
        self.assertEqual(self.items()[0]['paths'], [second])
        self.assertEqual(self.items()[0]['name'], 'My tool')

    def test_explicit_modes_stay_inside_install_without_title_identity_merging(self):
        first = 'DriveA:\\Games\\Example\\default.xex'
        alternate = 'DriveA:\\Games\\Example\\default_mp.xex'
        second = 'DriveB:\\Games\\Example\\default.xex'
        disc = 'DriveA:\\Games\\Example\\Disc 2\\default.xex'
        for index, path in enumerate((first, alternate, second, disc)):
            value = validate_xex(game_fixture()[:-1] + bytes([index]))
            self.store.record_inspection('console', path, value)
        self.store.label_file('console', alternate, {'mode': 'multiplayer', 'category': 'games'})
        items = self.items()
        self.assertEqual(len(items), 3)
        selected = next(item for item in items if item['install_path'] == first.rsplit('\\', 1)[0])
        self.assertEqual(selected['paths'], [first, alternate])
        self.assertEqual(len({item['id'] for item in items}), 3)
        self.assertNotIn('verified', str(items))

    def test_known_filename_duplicates_prefer_hdd_and_shallow_paths_without_granting_trust(self):
        preferred = ['hDd:\\Aurora\\Aurora.xex', 'hDd:\\Nfinite.xex', 'hDd:\\Plugins\\JRPC2.xex']
        copies = ['Nfinite:\\Aurora\\AURORA.xex', 'Nfinite:\\Nfinite.xex', 'Usb9:\\Plugins\\jrpc2.xex',
                  'hDd:\\StealthMirror\\Nfinite.xex']
        self.record(*copies, *preferred)
        self.store.label_file('console', copies[0], {'favorite': True})
        # Known-name preference applies even to differing observed bytes. It is not byte identity.
        self.store.record_inspection('console', preferred[0], self.value)
        self.store.record_inspection('console', copies[0], validate_xex(game_fixture()[:-1] + b'X'))
        result = self.store.library('console', 'installs')
        self.assertEqual({file['path'] for file in result['files']}, set(preferred))
        self.assertEqual(len(result['items']), 3)
        self.assertEqual(result['inventory_count'], 7)
        aurora = next(item for item in result['items'] if item['name'] == 'Aurora')
        self.assertFalse(aurora['favorite'])
        self.assertTrue(all(item['component']['reviewed'] is False for item in result['items']))
        self.assertEqual(len(self.store.library('console')['files']), 7)
        mirror = next(file for file in self.store.library('console')['files'] if file['path'] == copies[0])
        self.assertTrue(mirror['label']['favorite'])
        restarted = Workspace(self.store.path)
        self.assertEqual(restarted.library('console', 'installs'), result)
        self.assertEqual(restarted.library('other', 'installs')['items'], [])

    def test_known_duplicates_without_hdd_choose_a_real_path_and_preserve_distinct_filenames(self):
        self.record('Usb9:\\Aurora\\Aurora.xex', 'Drive7:\\Aurora.xex',
                    'HddEmu:\\Aurora\\Aurora.xex', 'Drive7:\\Plugins\\RPC.xex',
                    'Drive7:\\Plugins\\XRPC.xex')
        result = self.store.library('console', 'installs')
        self.assertEqual({file['path'] for file in result['files']},
                         {'Drive7:\\Aurora.xex', 'Drive7:\\Plugins\\RPC.xex', 'Drive7:\\Plugins\\XRPC.xex'})
        self.assertEqual(len(result['items']), 3)

    def test_matching_game_sha_collapses_copies_but_not_changed_or_uninspected_files(self):
        preferred = 'Hdd:\\Games\\Original\\default.xex'
        duplicate = 'Usb9:\\Games\\Copy\\default.xex'
        renamed = 'Extra7:\\Games\\Renamed\\game.xex'
        changed = 'Usb9:\\Games\\Changed\\default.xex'
        unread = 'Usb9:\\Games\\Unread\\default.xex'
        for path in (duplicate, renamed, preferred):
            self.store.record_inspection('console', path, dict(self.value, metadata={}))
        self.store.record_inspection('console', changed, validate_xex(game_fixture()[:-1] + b'X'))
        self.record(unread)
        result = self.store.library('console', 'installs')
        self.assertEqual({file['path'] for file in result['files']}, {preferred, changed, unread})
        self.assertEqual(len(result['items']), 3)
        self.assertEqual(result['inventory_count'], 5)
        self.assertEqual(len(self.store.library('console')['files']), 5)
        # Changing the listed size invalidates the saved hash, so that copy becomes distinct again.
        self.store.record_file('console', duplicate, self.value['size'] + 1)
        self.assertEqual(len(self.store.library('console', 'installs')['items']), 4)

    def test_device_scope_is_applied_before_duplicate_preference(self):
        for root in ('Hdd:\\', 'Usb9:\\'):
            self.record(root + 'Aurora\\Aurora.xex', root + 'Nfinite.xex')
            self.store.record_inspection('console', root + 'Games\\Example\\default.xex', self.value)
        combined = self.store.library('console', 'installs')
        self.assertEqual(len(combined['items']), 3)
        self.assertTrue(all(file['path'].startswith('Hdd:\\') for file in combined['files']))
        for root in ('Hdd:\\', 'Usb9:\\'):
            scoped = self.store.library('console', 'installs', root)
            self.assertEqual(len(scoped['items']), 3)
            self.assertTrue(all(file['path'].startswith(root) for file in scoped['files']))

    def test_container_helper_does_not_hide_child_install_or_turn_into_game(self):
        self.record('DriveA:\\Games\\helper.xex', 'DriveA:\\Games\\Example\\default.xex')
        self.assertEqual([item['name'] for item in self.items()], ['Example'])

    def test_root_dashboard_does_not_hide_game_or_homebrew_install(self):
        self.record('DriveA:\\default.xex', 'DriveA:\\Games\\default.xex',
                    'DriveA:\\Games\\Example\\default.xex',
                    'DriveA:\\Homebrew\\Tool\\tool.xex')
        self.assertEqual(len(self.items()), 3)
        self.assertNotIn('DriveA:\\default.xex', [path for item in self.items() for path in item['paths']])

    def test_plugin_and_title_in_same_folder_remain_separate(self):
        self.record('DriveA:\\Games\\Example\\default.xex')
        plugin = 'DriveA:\\Games\\Example\\helper.xex'
        self.store.record_inspection('console', plugin, dict(self.value, plugin=True))
        items = self.items()
        self.assertEqual(len(items), 2)
        self.assertEqual(next(item for item in items if item['kind'] == 'installation')['paths'],
                         ['DriveA:\\Games\\Example\\default.xex'])
        self.assertEqual(next(item for item in items if item['kind'] == 'plugin')['paths'], [plugin])

    def test_nonstandard_homebrew_hides_nested_auxiliary_executables(self):
        self.record('DriveA:\\Homebrew\\Tool\\launcher.xex',
                    'DriveA:\\Homebrew\\Tool\\worker\\helper.xex')
        self.assertEqual(len(self.items()), 1)
        self.assertEqual(self.items()[0]['paths'], ['DriveA:\\Homebrew\\Tool\\launcher.xex'])

    def test_explicit_hidden_entry_survives_restart_and_stays_target_scoped(self):
        hidden = 'DriveA:\\Homebrew\\Backups\\Custom\\launcher.xex'
        self.record(hidden)
        self.assertEqual(self.items(), [])
        self.store.label_file('console', hidden, {'name': 'Chosen app', 'category': 'homebrew'})
        restarted = Workspace(self.store.path)
        self.assertEqual(restarted.library('console')['items'][0]['paths'], [hidden])
        self.assertEqual(restarted.library('other')['items'], [])

    def test_iso_and_god_candidates_do_not_gain_xex_launch_or_identity(self):
        paths = ['DriveA:\\Games\\Example.iso', 'DriveA:\\Games\\Content\\00007000\\' + 'A' * 44]
        self.record(*paths)
        self.assertEqual({item['kind'] for item in self.items()}, {'iso', 'god'})
        self.assertTrue(all(item['identity'] is None for item in self.items()))

    def test_install_response_only_transmits_selected_entries_and_their_artwork(self):
        primary, extra = 'DriveA:\\Games\\Example\\default.xex', 'DriveA:\\Games\\Example\\unused.xex'
        self.record(primary, extra)
        result = self.store.library('console', 'installs')
        self.assertEqual([file['path'] for file in result['files']], [primary])
        self.assertEqual(result['inventory_count'], 2)
        self.assertNotIn('groups', result)
        self.assertEqual(len(self.store.library('console')['files']), 2)
        with self.assertRaises(ValueError):
            self.store.library('console', 'invented')

