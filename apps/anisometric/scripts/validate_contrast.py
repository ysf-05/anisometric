"""Verify rendered current appearances; preserve historical preview contrast receipts."""
import subprocess
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
subprocess.run(['npm', 'exec', 'playwright', 'test', 'tests/browser/contrast.spec.ts'], cwd=APP, check=True)
