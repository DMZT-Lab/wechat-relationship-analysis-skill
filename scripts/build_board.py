"""把评分报告放进看板页面，生成一个双击就能看的 HTML。

用法：python scripts/build_board.py report.json --out 看板.html
      python scripts/build_board.py --sync-demo    改过示例后，同步页面里的示例数据
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from check_report import check_report, read_json

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "打开看板.html"
SAMPLES = ROOT / "examples" / "synthetic"


def fill(page: str, slot: str, data: object) -> str:
    # 转义 < 之后，聊天或评语里的 </script> 不会截断页面。
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    pattern = re.compile(rf'(<script type="application/json" id="{slot}">).*?(</script>)', re.S)
    result, count = pattern.subn(lambda match: match[1] + text + match[2], page)
    if count != 1:
        raise ValueError(f"页面里应当有且只有一处 {slot}")
    return result


def demo_data() -> dict:
    return {
        "report": read_json(SAMPLES / "report.json"),
        "chats": [read_json(path) for path in [SAMPLES / "聊天记录_橘子岛.json", SAMPLES / "聊天记录_纸飞机.json"]],
    }


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="生成看板页面")
    parser.add_argument("report", type=Path, nargs="?")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--force", action="store_true", help="覆盖已有的输出文件")
    parser.add_argument("--sync-demo", action="store_true")
    args = parser.parse_args()
    page = PAGE.read_text(encoding="utf-8")
    if args.sync_demo:
        PAGE.write_bytes(fill(page, "demo-data", demo_data()).encode("utf-8"))
        print("示例数据已同步")
        return 0
    if not args.report or not args.out:
        parser.error("要写明报告文件和 --out 输出位置")
    try:
        report = read_json(args.report)
    except (OSError, ValueError) as error:
        print(f"报告读不了：{error}", file=sys.stderr)
        return 2
    problems = check_report(report)
    if problems:
        print("报告没有通过检查，未生成页面\n" + "\n".join(problems), file=sys.stderr)
        return 1
    out = args.out.resolve()
    if out == args.report.resolve():
        print("输出文件不能覆盖输入报告", file=sys.stderr)
        return 1
    if out.is_relative_to(ROOT):
        print("看板里有真实联系人，请存到 skill 文件夹外面", file=sys.stderr)
        return 1
    if out.exists() and not args.force:
        print(f"{out} 已经存在，要覆盖请加 --force", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(fill(page, "embedded-report", report).encode("utf-8"))
    print(f"已生成 {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
