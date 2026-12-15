import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from companion import Companion
from server import Bridge

class ScanFormats(unittest.TestCase):
    def test_candidates_are_layout_only(self):
        match=Companion.scan_candidate
        self.assertTrue(match('Usb:\\game.ISO','iso-god'))
        self.assertTrue(match('Usb:\\00007000\\'+'A'*44,'iso-god'))
        for path in ['Usb:\\default.xex','Usb:\\00007000\\'+'A'*44+'.data\\Data0000','Usb:\\other\\'+'A'*44]:
            self.assertFalse(match(path,'iso-god'))
        self.assertTrue(match('Usb:\\default.xex','xex'))
        self.assertFalse(match('Usb:\\game.iso','xex'))

    def test_disclaimer_required_before_scanning(self):
        with tempfile.TemporaryDirectory() as folder:
            bridge=Bridge('fixture');bridge.target='fixture';bridge.drives=['Usb:\\'];bridge.adapter=Mock()
            companion=Companion(bridge,Path(folder)/'test.db')
            request={'path':'Usb:\\','formats':'iso-god'}
            with self.assertRaisesRegex(ValueError,'disclaimer'):companion.dispatch('scan/start',request)
            bridge.adapter.assert_not_called()
            self.assertEqual(companion.dispatch('scan/start',dict(request,disclaimer_accepted=True))['state'],'running')
            self.assertEqual(companion.scan['formats'],'iso-god')

