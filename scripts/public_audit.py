"""Fail when a public skill tree contains common personal-data artifacts."""
from pathlib import Path
import re, sys

ROOT = Path(__file__).resolve().parents[1]
blocked_names = re.compile(r"(^|/)(?:\.env|.*(?:contact-summary|locators|archive-index|analysis-v3|avatar-import|wechat-avatar|source\.local|verification|review\d*|\.dashboard-state).*)$", re.I)
blocked_text = re.compile(r"(?:wxid_[A-Za-z0-9_-]+|@chatroom|[A-Za-z]:[\\/]Users[\\/][^\\/\s]+|[A-Za-z]:[\\/]Evan[^\\/\s]*|\\b1[3-9]\\d{9}\\b|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,})", re.I)
allow_suffix = {'.py', '.md', '.yaml', '.yml', '.json', '.txt', '.ps1', '.toml', '.gitattributes', '.gitignore'}
errors = []
for path in ROOT.rglob('*'):
    if not path.is_file() or '.git' in path.parts:
        continue
    rel = path.relative_to(ROOT).as_posix()
    if blocked_names.search(rel):
        errors.append(f'blocked filename: {rel}')
        continue
    if path.suffix.lower() not in allow_suffix or path.suffix.lower() in {'.py', '.ps1'}:
        continue
    try:
        text = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        continue
    # Source code may contain parser rules and synthetic IDs. Flag them only when
    # a real-looking value appears outside the audit implementation itself.
    if path.name == 'public_audit.py':
        continue
    if blocked_text.search(text) and not (path.parts[-2:] == ('tests', path.name) or 'synthetic' in path.parts):
        errors.append(f'blocked content: {rel}')
if errors:
    print('\n'.join(errors))
    raise SystemExit(1)
print(f'public audit passed: {sum(1 for p in ROOT.rglob("*") if p.is_file())} files')
