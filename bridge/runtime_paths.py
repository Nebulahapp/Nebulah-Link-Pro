"""Keep writable state beside the launcher; bundled assets may be temporary."""
import sys
from pathlib import Path

ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
ASSETS = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else ROOT

