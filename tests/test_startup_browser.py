import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from server import open_startup_browser


class StartupBrowserTests(unittest.TestCase):
    def test_phone_start_uses_chrome_when_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            chrome = Path(folder) / 'Google' / 'Chrome' / 'Application' / 'chrome.exe'
            chrome.parent.mkdir(parents=True)
            chrome.touch()
            with patch('server.webbrowser.BackgroundBrowser') as launch, patch('server.webbrowser.open') as default:
                launch.return_value.open.return_value = True
                self.assertTrue(open_startup_browser('http://127.0.0.1:8765/#pair=test', 'chrome', {'PROGRAMFILES': folder}))
                launch.assert_called_once_with(str(chrome))
                default.assert_not_called()

    def test_missing_chrome_keeps_default_browser(self):
        with patch('server.webbrowser.BackgroundBrowser') as launch, patch('server.webbrowser.open', return_value=True) as default:
            self.assertTrue(open_startup_browser('http://127.0.0.1:8765/', 'chrome', {}))
            launch.assert_not_called()
            default.assert_called_once()


if __name__ == '__main__':
    unittest.main()

