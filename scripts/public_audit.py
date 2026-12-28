"""Fail when a public skill tree contains common personal-data artifacts."""
from pathlib import Path
import re, sys

ROOT = Path(__file__).resolve().parents[1]
blocked_names = re.compile(r"(^|/)(?:\.env|.*(?:contact-summary|locators|archive-index|analysis-v3|avatar-import|wechat-avatar|source\.local|verification|review\d*|\.dashboard-state).*)$", re.I)
blocked_text = re.compile(r"(?:[A-Za-z]:\\\\Users\\\\Administrator|D:/Evan|C:/Users/Administrator|\\b1[3-9]\\d{9}\\b)")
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
    if blocked_text.search(text):
        errors.append(f'blocked content: {rel}')
if errors:
    print('\n'.join(errors))
    raise SystemExit(1)
print(f'public audit passed: {sum(1 for p in ROOT.rglob("*") if p.is_file())} files')
