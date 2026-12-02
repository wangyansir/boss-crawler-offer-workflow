import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_crawler_entry_stops_before_browser_import():
    result = subprocess.run(
        [sys.executable, 'scripts/stages/boss_post_interactive.py', '--ensure-login'],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert '已停用' in result.stderr


def test_contact_entry_stops_before_delivery_import():
    result = subprocess.run(
        [sys.executable, 'scripts/deliver/apply.py', 'assets', '--yes'],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert '已停用' in result.stderr
