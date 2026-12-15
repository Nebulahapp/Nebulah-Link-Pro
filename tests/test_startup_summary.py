import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from server import startup_summary, ADAPTER_VERSION

class StartupSummary(unittest.TestCase):
    def test_actual_local_files_and_configuration(self):
        text=startup_summary('configured-powershell.exe')
        self.assertIn(f'Backend adapter file: {ADAPTER_VERSION}',text)
        self.assertIn(f'Frontend adapter file: {ADAPTER_VERSION}',text)
        self.assertIn('COM binding: Explicit IXboxConsole dispatch',text)
        self.assertIn('PowerShell executable: configured-powershell.exe',text)
        self.assertNotIn('UPDATE MISMATCH',text)
        self.assertNotIn('Pairing token:',text)

    def test_mixed_and_missing_files_are_not_reported_current(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            text=startup_summary('unused',root)
            self.assertIn('UPDATE MISMATCH',text)
            self.assertIn('missing/unrecognized',text)
            (root/'bridge').mkdir();(root/'dist').mkdir()
            (root/'bridge/telemetry.ps1').write_text('adapter_version=4')
            (root/'dist/app.js').write_text(f'Telemetry adapter: {ADAPTER_VERSION}')
            (root/'bridge/ComDispatch.cs').write_text('old named wrapper')
            text=startup_summary('unused',root)
            self.assertIn('Backend adapter file: 4',text)
            self.assertIn('COM binding: Named COM dispatch',text)
            self.assertIn('UPDATE MISMATCH',text)

