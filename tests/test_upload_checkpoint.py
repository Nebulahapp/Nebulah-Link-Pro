"""Executable upload checks use staged fixture bytes; no console is contacted."""
import base64
import hashlib
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from hash_registry import verify_digest
from game_catalog import verify_game
from test_bridge import fixture
import test_companion as companion_fixtures


class UploadCheckpointTests(unittest.TestCase):
    setUp = companion_fixtures.CompanionTests.setUp
    adapter = companion_fixtures.CompanionTests.adapter

    def stage(self, content=None, name='Aurora.xex', build_id=None):
        content = fixture() if content is None else content
        state = self.c.dispatch('transfer/start', {'direction': 'upload', 'path': 'Usb3:\\Apps\\' + name,
                    'size': len(content), 'sha256': hashlib.sha256(content).hexdigest(),
                    'confirmed': True, 'upload_protocol': 2, 'build_id': build_id})
        self.c.dispatch('transfer/chunk', {'id': state['id'], 'offset': 0,
                                         'content': base64.b64encode(content).decode()})
        return self.c.dispatch('transfer/finish', {'id': state['id']})

    def approve(self, state):
        return self.c.dispatch('transfer/approve', {'id': state['id'], 'confirmed': True, 'consent': state['consent']})

    def mutations(self):
        return [action for action, data in self.calls if action in ('upload-file', 'rename-transfer', 'launch')]

    def test_unknown_executable_requires_fresh_report_then_explicit_approval(self):
        state = self.stage()
        self.assertEqual(state['phase'], 'checked')
        self.assertEqual(state['checkpoint']['sha256'], hashlib.sha256(fixture()).hexdigest())
        self.assertEqual(state['checkpoint']['component']['category'], 'homebrew')
        self.assertEqual(state['checkpoint']['registry']['status'], 'unknown')
        self.assertFalse(state['checkpoint']['registry']['eligible_for_install'])
        self.assertEqual(self.mutations(), [])
        approved = self.approve(state)
        self.assertEqual(approved['phase'], 'approved')
        self.assertNotIn('consent', approved)
        for _ in range(3): done = self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(done['state'], 'completed')
        self.assertEqual(self.files['Usb3:\\Apps\\Aurora.xex'], fixture())
        self.assertEqual(self.mutations(), ['upload-file', 'rename-transfer'])

    def test_no_approval_cannot_write_and_cancel_removes_host_stage(self):
        state = self.stage()
        local_path = Path(self.c.transfer['local_path'])
        with self.assertRaisesRegex(ValueError, 'Confirm the staged executable'):
            self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), [])
        self.assertFalse(local_path.exists())
        self.assertFalse(self.c.transfer_status()['remote_partial_possible'])

    def test_confirmation_expiry_wrong_token_and_missing_confirmation_fail_closed(self):
        for fault in ('expiry', 'token', 'confirmation'):
            with self.subTest(fault=fault):
                state = self.stage()
                request = {'id': state['id'], 'consent': state['consent'], 'confirmed': True}
                if fault == 'expiry': self.c.transfer['consent_expires'] = 0
                if fault == 'token': request['consent'] = 'wrong'
                if fault == 'confirmation': request['confirmed'] = False
                with self.assertRaises(ValueError): self.c.dispatch('transfer/approve', request)
                self.assertEqual(self.mutations(), [])

    def test_approval_is_single_use_and_cannot_survive_restart(self):
        state = self.stage()
        self.approve(state)
        with self.assertRaises(ValueError): self.approve(state)
        self.assertEqual(self.mutations(), [])
        state = self.stage()
        self.c.reset()
        with self.assertRaises(ValueError): self.approve(state)
        self.assertEqual(self.mutations(), [])

    def test_renaming_xex_to_bin_still_requires_checkpoint(self):
        state = self.stage(name='payload.bin')
        self.assertEqual(state['phase'], 'checked')
        self.assertIsNone(state['checkpoint']['component'])
        self.assertEqual(self.mutations(), [])

    def test_plugin_upload_is_storage_only_and_never_launches_or_loads(self):
        state = self.stage(fixture(9), 'JRPC2.xex')
        self.assertTrue(state['checkpoint']['plugin'])
        self.assertEqual(state['checkpoint']['component']['category'], 'plugins')
        self.assertEqual(self.mutations(), [])
        self.approve(state)
        for _ in range(3): self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), ['upload-file', 'rename-transfer'])
        self.assertNotIn('plugins/load', [action for action, data in self.calls])

    def test_corrupt_executable_and_changed_stage_never_write(self):
        with self.assertRaises(ValueError): self.stage(b'bad executable', 'Aurora.xex')
        self.assertEqual(self.mutations(), [])
        state = self.stage()
        self.approve(state)
        local_path = Path(self.c.transfer['local_path'])
        local_path.write_bytes(fixture()[:-1] + b'x')
        with self.assertRaisesRegex(ValueError, 'bytes changed'):
            self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), [])

    def test_changed_stage_before_first_finish_is_checked_from_actual_bytes(self):
        state = self.c.dispatch('transfer/start', {'direction': 'upload', 'path': 'Usb3:\\Apps\\Aurora.xex',
                    'size': 1024, 'sha256': hashlib.sha256(fixture()).hexdigest(), 'confirmed': True, 'upload_protocol': 2})
        self.c.dispatch('transfer/chunk', {'id': state['id'], 'offset': 0,
                                         'content': base64.b64encode(fixture()).decode()})
        Path(self.c.transfer['local_path']).write_bytes(fixture()[:-1] + b'x')
        with self.assertRaisesRegex(ValueError, 'bytes changed'):
            self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), [])

    def test_approved_confirmation_cannot_be_delayed_beyond_its_deadline(self):
        state = self.stage()
        self.approve(state)
        self.c.transfer['consent_expires'] = 0
        with self.assertRaisesRegex(ValueError, 'confirmation expired'):
            self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), [])

    def registry(self, state='candidate', digest=None):
        self.catalog = Path(self.tmp.name) / 'catalog.json'
        self.build = {'id': 'fixture-1', 'project': 'Synthetic fixture', 'version': '1', 'filename': 'Aurora.xex',
                      'repository': 'https://github.com/example/test', 'commit': 'a' * 40,
                      'sha256': digest or hashlib.sha256(fixture()).hexdigest(), 'size': 1024, 'state': state}
        self.write_registry()
        mock = patch('upload_checkpoint.verify_digest', side_effect=lambda d, s, expected=None: verify_digest(d, s, expected, self.catalog))
        mock.start()
        self.addCleanup(mock.stop)

    def write_registry(self):
        self.catalog.write_text(json.dumps({'schema_version': 1, 'builds': [self.build]}))

    def test_selected_build_mismatch_and_unknown_build_cannot_be_overridden(self):
        self.registry(digest='b' * 64)
        for build_id, error in (('fixture-1', 'mismatch'), ('absent', 'unknown-build')):
            with self.subTest(build_id=build_id), self.assertRaisesRegex(ValueError, error): self.stage(build_id=build_id)
            self.assertEqual(self.mutations(), [])

    def test_revocation_after_approval_blocks_send(self):
        self.registry()
        state = self.stage(build_id='fixture-1')
        self.assertEqual(state['checkpoint']['registry']['status'], 'candidate-match')
        self.assertFalse(state['checkpoint']['registry']['eligible_for_install'])
        self.approve(state)
        self.build.update(state='revoked', revocation_reason='Synthetic test revocation')
        self.write_registry()
        with self.assertRaisesRegex(ValueError, 'revoked'): self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), [])

    def test_review_catalog_revision_change_requires_another_confirmation(self):
        self.registry()
        state = self.stage()
        self.approve(state)
        self.build['version'] = '2'
        self.write_registry()
        with self.assertRaisesRegex(ValueError, 'catalog changed'):
            self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), [])

    def test_revocation_after_remote_verification_blocks_final_rename(self):
        self.registry()
        state = self.stage(build_id='fixture-1')
        self.approve(state)
        self.c.dispatch('transfer/finish', {'id': state['id']})
        self.c.dispatch('transfer/finish', {'id': state['id']})
        self.build.update(state='revoked', revocation_reason='Synthetic test revocation')
        self.write_registry()
        with self.assertRaisesRegex(ValueError, 'revoked'): self.c.dispatch('transfer/finish', {'id': state['id']})
        self.assertEqual(self.mutations(), ['upload-file'])
        self.assertNotIn('Usb3:\\Apps\\Aurora.xex', self.files)
        self.assertTrue(self.c.transfer_status()['remote_partial_possible'])

    def test_malformed_registry_or_game_catalog_blocks_before_console_write(self):
        self.registry()
        self.catalog.write_text('broken')
        with self.assertRaises(ValueError): self.stage()
        self.assertEqual(self.mutations(), [])
        self.write_registry()
        games = Path(self.tmp.name) / 'games.json'
        games.write_text('broken')
        with patch('upload_checkpoint.verify_game', side_effect=lambda value, name: verify_game(value, name, games)):
            with self.assertRaises(ValueError): self.stage()
        self.assertEqual(self.mutations(), [])

