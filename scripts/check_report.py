"""检查评分报告：八项分数是否在范围内，总分是否等于八项之和，依据能否在聊天记录里找到。

用法：python scripts/check_report.py report.json [--chat 聊天记录.json 另一份.txt ...]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 顺序、名称和满分与 references/scoring.md、打开看板.html 保持一致，tests 会核对。
DIMENSIONS = [
    ("intensity", "互动强度", 20),
    ("recent", "近期活跃", 15),
    ("stability", "持续稳定", 15),
    ("reciprocity", "双向与主动", 10),
    ("warmth", "情感温度", 15),
    ("depth", "关系深度", 10),
    ("overlap", "生活交集", 10),
    ("special", "特殊关系修正", 5),
]
BEIJING = timezone(timedelta(hours=8))


TIME = r"(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})日?[T\s]*(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?"


def parse_time(value: object) -> datetime | None:
    """认得的写法和页面一致。没写时区的时间按北京时间处理。"""
    match = re.fullmatch(TIME, str(value).strip())
    if not match:
        return None
    zone = BEIJING
    if match[7] == "Z":
        zone = timezone.utc
    elif match[7]:
        minutes = int(match[7][1:3]) * 60 + int(match[7][-2:])
        if minutes >= 1440 or int(match[7][-2:]) >= 60:
            return None
        zone = timezone(timedelta(minutes=-minutes if match[7][0] == "-" else minutes))
    try:
        return datetime(*(int(match[k] or 0) for k in range(1, 7)), tzinfo=zone)
    except ValueError:
        return None


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def defined_fields(value, keys):
    return isinstance(value, dict) and set(value) <= set(keys.split())


def valid_date(value):
    if not nonempty(value) or not re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def check_contact(contact: dict, label: str) -> list[str]:
    scores = contact.get("scores")
    if not isinstance(scores, dict):
        return [f"{label}：缺少八项得分"]
    problems = []
    for key, name, maximum in DIMENSIONS:
        value = scores.get(key)
        if type(value) is not int:
            problems.append(f"{label}：「{name}」没有给整数分")
        elif not 0 <= value <= maximum:
            problems.append(f"{label}：「{name}」是 {value} 分，应在 0 到 {maximum} 之间")
    known = {key for key, _, _ in DIMENSIONS}
    problems += [f"{label}：多出一项「{key}」" for key in scores if key not in known]
    if not problems and (type(contact.get("total")) is not int or contact.get("total") != sum(scores.values())):
        problems.append(f"{label}：总分写的是 {contact.get('total')}，八项相加是 {sum(scores.values())}")
    if contact.get("confidence") not in ("高", "中", "低"):
        problems.append(f"{label}：置信度要写高、中或低")
    if not isinstance(contact.get("comment"), str) or not contact["comment"].strip():
        problems.append(f"{label}：缺少评语")
    if not defined_fields(contact, "id name scores total confidence comment evidence reasons period gaps previous_total scored_at first_message"):
        problems.append(f"{label}：联系人带有报告格式之外的字段")
    reasons = contact.get("reasons", {})
    if not isinstance(reasons, dict) or set(reasons) - known or not all(nonempty(v) for v in reasons.values()):
        problems.append(f"{label}：分项说明格式不正确")
    gaps = contact.get("gaps", [])
    if not isinstance(gaps, list) or not all(nonempty(v) for v in gaps):
        problems.append(f"{label}：gaps 必须是文字列表")
    period = contact.get("period")
    if "period" in contact and (not defined_fields(period, "start end") or
            not all(valid_date(period.get(k)) for k in ("start", "end")) or period["start"] > period["end"]):
        problems.append(f"{label}：分析日期范围不正确")
    for key in ("first_message", "scored_at"):
        if key in contact and not (valid_date(contact[key]) or parse_time(contact[key])):
            problems.append(f"{label}：{key} 格式不正确")
    if "previous_total" in contact and (type(contact["previous_total"]) is not int or not 0 <= contact["previous_total"] <= 100):
        problems.append(f"{label}：上次总分格式不正确")
    evidence = contact.get("evidence", [])
    if not isinstance(evidence, list):
        return problems + [f"{label}：evidence 必须是列表"]
    for item in evidence:
        if (not defined_fields(item, "time note message_id chat") or parse_time(item.get("time")) is None
                or not nonempty(item.get("note")) or any(k in item and not nonempty(item[k]) for k in ("message_id", "chat"))):
            problems.append(f"{label}：依据的时间、说明或标识不正确")
            break
    return problems


def check_report(report: object) -> list[str]:
    if not isinstance(report, dict) or report.get("format") != "wechat-relationship-report":
        return ["这不是评分报告，format 应为 wechat-relationship-report"]
    if not defined_fields(report, "format version generated_at contacts pending"):
        return ["报告带有未声明的字段，请按报告格式清理后重试"]
    if type(report.get("version")) is not int or report.get("version") != 1:
        return [f"报告版本是 {report.get('version')}，目前只支持版本 1"]
    if not isinstance(report.get("contacts"), list):
        return ["缺少 contacts 列表"]
    problems, seen = [], set()
    pending = report.get("pending", [])
    if not isinstance(pending, list) or any(
        not defined_fields(x, "id name reason") or not nonempty(x.get("name")) or
        not nonempty(x.get("reason")) or ("id" in x and not nonempty(x["id"])) for x in pending
    ):
        problems.append("pending 必须是含姓名和原因的列表")
    if not valid_date(report.get("generated_at")):
        problems.append("缺少生成日期 generated_at")
    for index, contact in enumerate(report["contacts"], 1):
        if not isinstance(contact, dict) or not nonempty(contact.get("id")) or not nonempty(contact.get("name")):
            problems.append(f"第 {index} 位联系人：缺少 id 或 name")
            continue
        if contact["id"] in seen:
            problems.append(f"{contact['name']}：id 重复")
        seen.add(contact["id"])
        problems += check_contact(contact, contact["name"])
    return problems


def load_chat(path: Path) -> tuple[str, set[datetime], dict[str, datetime | None], bool]:
    """返回会话标识、全部消息时间、消息 ID 对应的时间。标识的取法见 references/report-format.md。"""
    if path.suffix.lower() == ".txt":
        text = read_text(path)
        title = re.search(r"^会话：(.+)$", text[:500], re.M)
        # 只读取消息头。带方括号的导出文件不混用宽松格式。
        full = re.compile(r"^\[(" + TIME + r")\] \[.+?\] \[.+?\]$")
        before = re.compile(r"^(" + TIME + r")\s+\S.{0,40}$")
        after = re.compile(r"^\S.{0,40}?\s+(" + TIME + r")$")
        lines = text.splitlines()
        typed = any(full.match(line) for line in lines)
        times = set()
        skip = 0
        for line in lines:
            forward = re.fullmatch(r"转发记录 \d+：\S+，原始消息 (\d+) 条", line)
            if forward and typed:
                skip = int(forward[1])
                continue
            header = full.match(line) if typed else (before.match(line) or after.match(line))
            if header and skip:
                skip -= 1
            elif header:
                times.add(parse_time(header[1]))
        return f"name:{title[1].strip() if title else path.stem}", times - {None}, {}, False
    data = read_json(path)
    if not isinstance(data, dict) or not isinstance(data.get("messages"), list):
        raise ValueError(f"{path.name} 里没有聊天消息")
    meta = data.get("metadata") or {}
    if not isinstance(meta, dict):
        raise ValueError("metadata 格式不正确")
    times, ids = set(), {}
    for item in data["messages"]:
        if not isinstance(item, dict):
            continue
        moment = parse_time(item.get("time"))
        if moment is None and type(item.get("timestamp")) in (int, float):
            stamp = item["timestamp"]
            if stamp >= 1e12:
                stamp /= 1000
            if 0 < stamp < 4102444800:
                moment = datetime.fromtimestamp(stamp, BEIJING)
        if moment is None or item.get("sender_role") in ("system", "unknown"):
            continue
        times.add(moment)
        server = item.get("server_id")
        message_id = str(server if server and server != "0" else item.get("id") or "")
        if message_id not in ("", "0"):
            ids[message_id] = moment
    key = str(meta.get("chat_username") or f"name:{meta.get('chat') or path.stem}")
    return key, times, ids, meta.get("chat_type") == "group" or key.endswith("@chatroom")


def check_evidence(report: dict, chats: list[tuple]) -> tuple[list[str], int, list[str]]:
    """核对依据是否真实存在。返回问题、核对过的条数、没能核对的说明。"""
    known: dict[str, tuple[set[datetime], dict[str, datetime | None]]] = {}
    groups = set()
    for key, times, ids, *kind in chats:
        if kind and kind[0]:
            groups.add(key)
        if key.startswith("name:") and key in known:
            raise ValueError(f"有两份聊天都叫「{key[5:]}」，请改成各自的名字")
        old = known.setdefault(key, (set(), {}))
        old[0].update(times)
        old[1].update(ids)
    problems, checked, skipped = [], 0, []
    for contact in report["contacts"]:
        evidence = contact.get("evidence") or []
        if not evidence:
            skipped.append(f"{contact['name']}：报告里没有写依据")
        missing = 0
        for item in evidence:
            key = str(item.get("chat") or contact["id"])
            source = known.get(key)
            if source and key != contact["id"] and key not in groups:
                problems.append(f"{contact['name']}：不能引用他人的私聊，群聊需明确标识来源")
                continue
            if source is None:
                missing += 1
                continue
            message_id = str(item.get("message_id") or "")
            moment = parse_time(item["time"])
            if moment not in source[0]:
                problems.append(f"{contact['name']}：聊天记录里没有 {item['time']} 这条消息")
            elif message_id and source[1].get(message_id) != moment:
                problems.append(f"{contact['name']}：{item['time']} 和 message_id {message_id} 不是同一条消息")
            elif key in groups or key.startswith("name:") or (source[1] and not message_id):
                skipped.append(f"{contact['name']}：仅匹配到时间或群聊记录，请人工确认发言人和上下文")
            else:
                checked += 1
        if missing:
            skipped.append(f"{contact['name']}：有 {missing} 条依据没找到对应的聊天文件")
    return problems, checked, skipped


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("gb18030")


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="检查评分报告")
    parser.add_argument("report", type=Path)
    parser.add_argument("--chat", type=Path, nargs="+", action="extend", default=[], help="聊天记录 JSON 或 TXT，可以传多份，用来核对依据")
    args = parser.parse_args()
    try:
        report = read_json(args.report)
        chats = [load_chat(path) for path in args.chat]
    except (OSError, ValueError) as error:
        print(f"文件读不了：{error}", file=sys.stderr)
        return 2
    problems = check_report(report)
    if problems:
        print("\n".join(problems))
        return 1
    try:
        problems, checked, skipped = check_evidence(report, chats)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    if problems:
        print("\n".join(problems))
        return 1
    print(f"{len(report['contacts'])} 位联系人的分数格式及加总正确，匹配了 {checked} 条私聊依据的位置")
    if skipped:
        print("没有核对的：\n" + "\n".join(skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
