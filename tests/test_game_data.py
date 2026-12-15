import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from companion import Workspace
from game_paths import GamePaths
from game_data import write_game_data


class LocalGameData(unittest.TestCase):
    def test_saved_and_pulled_data_survives_restart_and_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            w=Workspace(root/'companion.sqlite3')
            g=GamePaths(root/'games.sqlite3')
            g.save('console','BO2','Usb:\\Games\\','default_mp.xex','multiplayer')
            w.favorite('console','Usb:\\Games\\default_mp.xex','BO2',False,'zombies')
            w.profile_save({'name':'Living room','target':'console'})
            w.record_launch('console','Usb:\\Games\\default_mp.xex')
            w.record_file('console','Usb:\\Games\\default_mp.xex',100)
            info=json.dumps({'id':'415608C3','title':{'full':'Black Ops II'}}).encode()
            with patch('companion.remote_bytes',side_effect=[info,b'\xff\xd8\xfftest']):w.title('415608C3',True)
            c={'id':'test','title':'BO2','filename':'default_mp.xex','provenance':'Synthetic fixture',
               'title_id':'415608C3','media_id':'12345678','version':'00000001','base_version':'00000001',
               'sha256':'a'*64,'size':100,'state':'candidate','unmodified':False}
            w.save_candidate(c)
            Workspace(root/'companion.sqlite3');GamePaths(root/'games.sqlite3')
            data=json.loads((root/'game-data.json').read_text())
            self.assertEqual(data['games'][0]['mode'],'multiplayer')
            self.assertEqual(data['favorites'][0]['mode'],'zombies')
            self.assertEqual(data['titles'][0]['data']['title'],'Black Ops II')
            self.assertTrue(data['titles'][0]['data']['cover'].startswith('data:image/jpeg'))
            self.assertEqual(data['candidates'][0]['data'],c)
            self.assertEqual(len(data['recent']),1)
            self.assertEqual(len(data['library']),1)
            self.assertEqual(data['profiles'][0]['target'],'console')
            w.remove_favorite('console','Usb:\\Games\\default_mp.xex')
            g.remove('console',g.list('console')[0]['id'])
            data=json.loads((root/'game-data.json').read_text())
            self.assertEqual(data['favorites'],[]);self.assertEqual(data['games'],[])
            self.assertEqual(len(data['candidates']),1)

    def test_interrupted_replace_preserves_json_and_retry_recovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Workspace(Path(tmp)/'companion.sqlite3')
            path=Path(tmp)/'game-data.json';original=path.read_bytes()
            with patch('game_data.os.replace',side_effect=OSError('disk failure')):
                with self.assertRaises(OSError):w.favorite('console','Usb:\\default.xex','Game',False)
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(list(Path(tmp).glob('.game-data-*.tmp')),[])
            write_game_data(tmp)
            self.assertEqual(len(json.loads(path.read_text())['favorites']),1)

