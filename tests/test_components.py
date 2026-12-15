"""Offline classification and strict folder-scope regressions."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from component_catalog import ComponentCatalogError, classify_component, library_collection, load_components
from companion import Workspace
from test_bridge import Fake, fixture
import test_companion as companion_fixtures


class ComponentTests(unittest.TestCase):
    def test_catalogue_requires_evidence_and_cannot_grant_trust(self):
        data, revision = load_components()
        self.assertEqual(len(revision), 64)
        self.assertEqual(len(data['components']), 17)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'components.json'
            for change in ('trusted', 'source', 'hash-review', 'malformed'):
                value = copy.deepcopy(data)
                if change == 'trusted': value['components'][0]['trusted'] = True
                if change == 'source': value['components'][0]['sources'] = ['http://example.com/file']
                if change == 'hash-review': value['observed_hashes'][0]['reviewed'] = True
                if change == 'malformed': value = []
                path.write_text(json.dumps(value))
                with self.subTest(change=change), self.assertRaises(ComponentCatalogError): load_components(path)

    def test_exact_aliases_not_prefixes_and_generic_launchers_need_known_folder(self):
        for name, category in [('Aurora.xex', 'homebrew'), ('JRPC.xex', 'plugins'), ('JRPC2.xex', 'plugins'),
                               ('RPC.xex', 'plugins'), ('xmdb.xex', 'plugins'), ('Nfinite.xex', 'stealth'),
                               ('xbGuard.xex', 'stealth'), ('Teathered.xex', 'stealth'), ('Snes360.xex', 'emulators')]:
            with self.subTest(name=name):
                result = classify_component('Drive7:\\Apps\\' + name)
                self.assertEqual(result['category'], category)
                self.assertFalse(result['reviewed'])
        for name in ('AuroraHelper.xex', 'NfiniteWorker.xex', 'default.xex', 'launch.xex'):
            self.assertIsNone(classify_component('Drive7:\\Apps\\Example\\' + name))
        self.assertEqual(classify_component('Drive7:\\Homebrew\\DL30\\launch.xex')['id'], 'dashlaunch')
        self.assertIsNone(classify_component('Drive7:\\Homebrew\\DL30\\helper.xex'))
        self.assertIsNone(classify_component('Drive7:\\Aurora\\tools\\default.xex'))

    def test_observed_digest_identifies_renamed_bytes_without_review_or_compatibility(self):
        observed = load_components()[0]['observed_hashes'][0]
        result = classify_component('Drive7:\\Apps\\renamed.xex',
                                    {'hash': observed['sha256'], 'size': observed['size'], 'plugin': False})
        self.assertEqual(result['id'], 'xelllaunch')
        self.assertEqual(result['basis'], 'observed-hash')
        self.assertFalse(result['reviewed'])
        self.assertTrue(result['observed_hash_match'])
        for size, plugin in ((observed['size'] + 1, False), (observed['size'], True)):
            self.assertIsNone(classify_component('Drive7:\\Apps\\renamed.xex',
                                                {'sha256': observed['sha256'], 'size': size, 'plugin': plugin}))

    def test_structural_plugin_flag_overrides_homebrew_filename_hint(self):
        result = classify_component('Drive7:\\Homebrew\\Aurora.xex', {'plugin': True})
        self.assertEqual(result['category'], 'plugins')
        self.assertFalse(result['reviewed'])

    def test_only_immediate_five_collection_folders_are_allowed(self):
        for folder in ('Games', 'Plugins', 'Homebrew', 'Apps', 'Emulators'):
            self.assertIsNotNone(library_collection('Storage9:\\' + folder.upper() + '\\default.xex'))
        for path in ('Storage9:\\', 'Storage9:\\Aurora.xex', 'Storage9:\\Aurora\\default.xex',
                     'Storage9:\\Other\\Games\\default.xex', 'Storage9:\\GamesBackup\\default.xex'):
            self.assertIsNone(library_collection(path))

    def test_recognized_apps_expand_scope_but_unknown_titles_and_labels_do_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Workspace(Path(tmp) / 'library.db')
            outside = ['DriveA:\\Aurora.xex', 'DriveA:\\Nfinite.xex', 'DriveA:\\DL30\\launch.xex',
                       'DriveA:\\Other\\Games\\default.xex']
            inside = ['DriveA:\\Homebrew\\Aurora\\Aurora.xex', 'DriveA:\\Games\\Example\\default.xex',
                      'DriveA:\\Plugins\\JRPC2.xex', 'DriveA:\\Apps\\xbGuard.xex',
                      'DriveA:\\Emulators\\Snes360\\default.xex']
            store.record_files('console', [(path, 1024) for path in outside + inside])
            for path in outside: store.label_file('console', path, {'name': 'Outside', 'category': 'homebrew'})
            restarted = Workspace(store.path)
            result = restarted.library('console', 'installs')
            self.assertEqual({file['path'] for file in result['files']}, set(inside[1:]+outside[:3]))
            self.assertEqual(result['inventory_count'], 9)
            self.assertEqual({item['name'] for item in result['items']}, {'Example', 'JRPC2', 'xbGuard', 'Snes360', 'Outside'})
            self.assertEqual({item['kind'] for item in result['items']}, {'installation', 'plugin', 'stealth'})
            self.assertEqual(len(restarted.library('console')['files']), 9)
            with self.assertRaises(ValueError):store.label_file('console', inside[2], {'mode': 'campaign'})

    def test_known_modules_cannot_get_title_tickets_even_with_application_flags(self):
        bridge = Fake()
        self.addCleanup(bridge.test_workspace.cleanup)
        for name in ('JRPC2.xex', 'Nfinite.xex', 'xmdb.xex', 'xbGuard.xex', 'Teathered.xex'):
            with self.subTest(name=name):
                result = bridge.dispatch('validate', {'path': 'Test:\\Plugins\\' + name})
                self.assertFalse(result['plugin'])
                self.assertIsNone(result['ticket'])
                self.assertTrue(result['launch_block_reason'])
        self.assertFalse(bridge.launched)


class ScopedScanTests(unittest.TestCase):
    setUp = companion_fixtures.CompanionTests.setUp
    adapter = companion_fixtures.CompanionTests.adapter

    def test_scan_finds_recognized_apps_outside_collections_and_keeps_unknown_titles_scoped(self):
        self.files = {'Usb3:\\Aurora.xex': fixture(), 'Usb3:\\Nfinite.xex': fixture(),
                      'Usb3:\\DL30\\launch.xex': fixture(), 'Usb3:\\GamesBackup\\default.xex': fixture(),
                      'Usb3:\\Other\\Games\\default.xex': fixture(),
                      'Usb3:\\Games\\Example\\default.xex': fixture(),
                      'Usb3:\\Homebrew\\Aurora\\default.xex': fixture(),
                      'Usb3:\\Homebrew\\Aurora\\Aurora.xex': fixture(),
                      'Usb3:\\Plugins\\JRPC2.xex': fixture(9),
                      'Usb3:\\Apps\\xbGuard.xex': fixture(9),
                      'Usb3:\\Emulators\\Snes360\\default.xex': fixture()}
        state = self.c.dispatch('scan/start', {'path': 'Usb3:\\', 'view': 'installs', 'depth': 6})
        while state['state'] == 'running': state = self.c.dispatch('scan/step', {'id': state['id']})
        browsed = companion_fixtures.CompanionTests.browsed_paths(self)
        self.assertIn('Usb3:\\DL30\\', browsed)
        self.assertEqual(state['found'], 9)
        result = self.c.dispatch('library/list', {'view': 'installs'})
        self.assertEqual(len(result['items']), 8)
        self.assertEqual({item['name'] for item in result['items']}, {'Aurora', 'Example', 'JRPC2', 'xbGuard', 'Snes360', 'Nfinite', 'DashLaunch'})
        self.assertTrue(all(action in ('browse','browse-many') for action, data in self.calls))

    def test_unknown_drive_scan_is_rejected_before_any_console_call(self):
        for path in ('Missing7:\\DL30\\', 'Missing7:\\Games\\'):
            with self.assertRaises(ValueError): self.c.dispatch('scan/start', {'path': path, 'view': 'installs'})
        self.assertEqual(self.calls, [])

    def test_independent_roots_return_games_homebrew_services_and_emulators_for_only_that_root(self):
        self.b.drives.append('Extra7:\\')
        self.files={root+suffix:fixture() for root in self.b.drives for suffix in
                    ('Games\\Example\\default.xex','Aurora\\Aurora.xex','xbGuard.xex',
                     'Snes360\\default.xex','Unrelated\\helper.xex','Aurora\\tools\\default.xex')}
        for root in self.b.drives:
            state=self.c.dispatch('scan/start',{'path':root,'view':'installs','depth':6})
            while state['state']=='running':state=self.c.dispatch('scan/step',{'id':state['id']})
            self.assertEqual(state['found'],4)
            result=self.c.dispatch('library/list',{'view':'installs','root':root})
            self.assertEqual(len(result['items']),4)
            self.assertTrue(all(file['path'].startswith(root) for file in result['files']))
            self.assertEqual({category for item in result['items'] for category in item['categories']},
                             {'games','homebrew','stealth','emulators'})
        # Known files collapse across roots; unread games have no measured hash yet.
        self.assertEqual(len(self.c.dispatch('library/list',{'view':'installs'})['items']),5)
        self.assertTrue(all(action in ('browse','browse-many') for action,data in self.calls))

    def test_library_root_must_be_a_discovered_root_and_matching_is_case_insensitive(self):
        self.c.store.record_files('ConsoleA',[('USB3:\\Games\\Example\\default.xex',1024),
                                            ('Usb31:\\Games\\Other\\default.xex',1024)])
        result=self.c.dispatch('library/list',{'view':'installs','root':'usb3:\\'})
        self.assertEqual([file['path'] for file in result['files']],['USB3:\\Games\\Example\\default.xex'])
        for root in ('Missing7:\\','Usb3:\\Games\\'):
            with self.assertRaises(ValueError):self.c.dispatch('library/list',{'view':'installs','root':root})
        self.assertEqual(self.calls,[])

