"""Fail when a public skill tree contains common personal-data artifacts."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
blocked_names = re.compile(r"(^|/)(?:\.env|.*(?:contact-summary|locators|archive-index|analysis-v3|avatar-import|wechat-avatar|source\.local|verification|review\d*|\.dashboard-state).*)$", re.I)
blocked_text = re.compile(
    r"wxid_[A-Za-z0-9_-]+|[\w-]+@chatroom|(?<![A-Za-z0-9_])[A-Za-z]:[\\/]"
    r"|(?<!\d)1[3-9]\d{9}(?!\d)|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    re.I,
)
allow_suffix = {'.py', '.md', '.svg', '.yaml', '.yml', '.json', '.txt', '.ps1', '.toml'}
# Only these literal fixtures in the test sources are synthetic.
test_ids = {
    "wxid_example", "wxid_example_abcd", "wxid_friend", "wxid_other",
    "wxid_test", "wxid_owner_account", "wxid_without_messages", "12345@chatroom",
}
errors = []
scanned = 0
ignored_dirs = {'.git', '.venv', 'venv', '__pycache__', '.pytest_cache'}
for path in ROOT.rglob('*'):
    if not path.is_file() or ignored_dirs.intersection(path.relative_to(ROOT).parts):
        continue
    rel = path.relative_to(ROOT).as_posix()
    if blocked_names.search(rel):
        errors.append(f'blocked filename: {rel}')
        continue
    if path.suffix.lower() not in allow_suffix and path.name not in {'.gitignore', '.gitattributes', 'LICENSE'}:
        continue
    try:
        text = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        errors.append(f'unreadable text: {rel}')
        continue
    scanned += 1
    if rel == 'references/export.md':
        # The export guide uses a generic example directory.
        text = re.sub(r"\b[A-Z]:\\WeChatExports(?=')", "", text)
    fixture_source = rel == 'scripts/public_audit.py' or (rel.startswith('tests/test_') and path.suffix == '.py')
    for match in blocked_text.finditer(text):
        if fixture_source and match[0] in test_ids:
            continue
        errors.append(f'blocked content: {rel}')
        break
if errors:
    print('\n'.join(errors))
    raise SystemExit(1)
print(f'public audit passed: {scanned} text files scanned')
