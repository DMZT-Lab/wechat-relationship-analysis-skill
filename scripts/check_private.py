"""把本文件夹发给别人之前跑一遍，找出误放进来的聊天文件、账号、手机号和本机路径。

用法：python scripts/check_private.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".py", ".mjs", ".md", ".json", ".html"}
DATA = {f"examples/synthetic/{name}" for name in ("report.json", "聊天记录_橘子岛.json", "聊天记录_纸飞机.json")}
SUPPORT = {".gitattributes", ".gitignore", "agents/openai.yaml", "LICENSE", "licenses/wcdb-key-tool-MIT.txt", "licenses/wechat-decrypt-MIT.txt"}
SKIP = {".git", "__pycache__"}
PATTERNS = {
    "微信号": re.compile(r"wxid_[A-Za-z0-9]{4,}|\d{5,}@chatroom"),
    "手机号": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "邮箱": re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}"),
    "本机路径": re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/](?!/)\w|/(?:Users|home)/\w"),
}


def scan(root: Path) -> list[str]:
    problems = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if not path.is_file() or SKIP.intersection(path.relative_to(root).parts):
            continue
        suffix = path.suffix.lower()
        if rel == "assets/board.png":
            continue
        if (suffix not in TEXT and rel not in SUPPORT) or (suffix == ".json" and rel not in DATA):
            problems.append(f"不该出现的文件：{rel}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        problems += [f"{name}：{rel}" for name, pattern in PATTERNS.items() if pattern.search(text)]
        if suffix == ".html" and 'id="embedded-report">null<' not in text:
            problems.append(f"页面里带着评分报告：{rel}")
    return problems


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    problems = scan(ROOT)
    print("\n".join(problems) if problems else "没有发现私人数据。图片和人名脚本认不出来，请自己再看一遍。")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
