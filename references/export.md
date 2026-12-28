# Export operations

Install the isolated environment on Windows.

```powershell
scripts/setup.ps1 -WithTests
$python = Join-Path $env:LOCALAPPDATA 'wechat-chat-export\venv\Scripts\python.exe'
$exporter = Join-Path $PWD 'scripts\export_wechat.py'
```

List candidates first.

```powershell
& $python -B $exporter --list-chats 'project'
```

Export a selected chat.

```powershell
& $python -B $exporter --chat 'exact-name-or-id' --start '2026-01-01T00:00:00+08:00' --end '2026-02-01T00:00:00+08:00' --output-root 'D:\WeChatExports'
```

Use `--all-history` only for the initial baseline. Later runs must use the last successful checkpoint. The exporter keeps TXT and JSON together and does not claim media-body completeness when only a type or description is available.
