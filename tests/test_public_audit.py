from pathlib import Path
import subprocess, sys

ROOT = Path(__file__).parents[1]

def test_public_audit():
    result = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'public_audit.py')], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr

def test_synthetic_fixture_has_no_personal_identifiers():
    text = (ROOT / 'examples' / 'synthetic' / 'contacts.json').read_text(encoding='utf-8')
    assert 'wxid_' not in text and '@chatroom' not in text
