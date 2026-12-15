"""Pin the small public COM dispatch mapping; not a Windows integration test."""
import re
import unittest
from pathlib import Path

class DispatchContract(unittest.TestCase):
    def test_console_member_ids(self):
        source=(Path(__file__).resolve().parents[1]/'bridge/ComDispatch.cs').read_text()
        expected={'ConnectTimeout':21,'ConversationTimeout':22,'Drives':120,'ConsoleType':170,
                  'OpenConnection':110,'CloseConnection':111,'SendTextCommand':112,
                  'ReceiveSocketLine':113,'RunningProcessInfo':102,'DebugTarget':51,
                  'DirectoryFiles':127,'GetFileObject':140,'ReceiveFile':131,'Reboot':100}
        found={name:int(number) for name,number in re.findall(r'Dispatch\.(?:Call|Get|Set)\(native, "([^"]+)", (\d+)',source)}
        self.assertEqual(found,expected)
        self.assertIn('Dispatch.Get(module, "ModuleInfo", 0)', source)
        self.assertNotIn('Dispatch.Get(module, "Name"', source)
        self.assertIn('Marshal.QueryInterface',source)
        self.assertIn('[DispId(142)] void DeleteFile',source)
        self.assertIn('console.DeleteFile(path)',source)

