"""运行：python -B -m unittest discover tests"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_board import PAGE, demo_data, fill  # noqa: E402
from check_private import scan  # noqa: E402
from check_report import DIMENSIONS, check_evidence, check_report, load_chat  # noqa: E402


def run(script, *args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")


class Tests(unittest.TestCase):
    def setUp(self):
        self.demo = demo_data()
        self.chats = [load_chat(path) for path in (ROOT / "examples/synthetic").glob("聊天记录_*.json")]

    def test_sample_passes(self):
        self.assertEqual(check_report(self.demo["report"]), [])
        problems, checked, skipped = check_evidence(self.demo["report"], self.chats)
        self.assertEqual((problems, checked, len(skipped)), ([], 5, 4))

    def test_bad_reports(self):
        for change in (
            lambda c: c["scores"].update(warmth=16), lambda c: c["scores"].update(warmth=True), lambda c: c["scores"].pop("depth"),
            lambda c: c["scores"].update(extra=1), lambda c: c.update(total=77), lambda c: c.update(confidence="很高"), lambda c: c.update(comment=" "),
        ):
            report = deepcopy(self.demo["report"])
            change(report["contacts"][0])
            self.assertTrue(check_report(report))
        self.assertTrue(check_report([]))

    def test_made_up_evidence(self):
        report = deepcopy(self.demo["report"])
        report["contacts"][0]["evidence"][0]["time"] = "2026-10-18T09:11:00+08:00"
        self.assertEqual(len(check_evidence(report, self.chats)[0]), 1)

    def test_time_and_id_must_be_the_same_message(self):
        report = deepcopy(self.demo["report"])
        report["contacts"][0]["evidence"][0]["message_id"] = "demo-orange-0001"
        self.assertIn("不是同一条", check_evidence(report, self.chats)[0][0])

    def test_same_name_txt_is_refused(self):
        chat = ("name:聊天记录", set(), {})
        with self.assertRaises(ValueError):
            check_evidence({"contacts": []}, [chat, chat])

    def test_format_example_is_valid(self):
        text = (ROOT / "references/report-format.md").read_text(encoding="utf-8")
        self.assertEqual(check_report(json.loads(re.search(r"```json\n(.*?)```", text, re.S)[1])), [])

    def test_txt_and_group_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            private, group = Path(folder) / "小周.txt", Path(folder) / "g.json"
            private.write_bytes("2026/1/3 9:00 我\n在吗\n2026/1/3 9:05 小周\n在\n".encode("gb18030"))
            group.write_text(json.dumps({"metadata": {"chat_username": "team", "chat_type": "group"}, "messages": [{"timestamp": 1767402000}]}), encoding="utf-8")
            chats = [load_chat(private), load_chat(group)]
        contact = {"id": "name:小周", "name": "小周", "evidence": [
            {"time": "2026-01-03T09:05:00+08:00", "note": "x"}, {"time": "2026-01-03T01:00:00Z", "chat": "team", "note": "x"}]}
        problems, checked, manual = check_evidence({"contacts": [contact]}, chats)
        self.assertEqual((problems, checked, len(manual)), ([], 0, 2))
        self.assertTrue(all("人工确认" in item for item in manual))
        contact["id"] = "写错了"
        problems, checked, manual = check_evidence({"contacts": [contact]}, chats)
        self.assertEqual((problems, checked, len(manual)), ([], 0, 2))
        self.assertIn("小周：有 1 条依据没找到对应的聊天文件", manual)

    def test_rules_match_everywhere(self):
        table = re.findall(r"^\| (\S+) `(\w+)` \| (\d+) \|", (ROOT / "references/scoring.md").read_text(encoding="utf-8"), re.M)
        page = re.findall(r"\['(\w+)', '(\S+?)', (\d+),", PAGE.read_text(encoding="utf-8"))
        expected = [(key, name, str(maximum)) for key, name, maximum in DIMENSIONS]
        self.assertEqual([(key, name, maximum) for name, key, maximum in table], expected)
        self.assertEqual(page, expected)
        rules = re.findall(r"^  \['\w+', '\S+?', \d+, '(.+?)'\]", PAGE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(len(rules), 8)
        for rule in rules:
            self.assertIn(f"| {rule} |", (ROOT / "references/scoring.md").read_text(encoding="utf-8"))
        self.assertEqual(sum(maximum for _, _, maximum in DIMENSIONS), 100)

    def test_board_cannot_be_broken_by_text(self):
        report = deepcopy(self.demo["report"])
        report["contacts"][0]["comment"] = "</script><b>x"
        page = fill(PAGE.read_text(encoding="utf-8"), "embedded-report", report)
        self.assertEqual(json.loads(re.search(r'id="embedded-report">(.*?)</script>', page, re.S)[1]), report)

    def test_build(self):
        sample = ROOT / "examples/synthetic/report.json"
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "新目录" / "看板.html"
            self.assertEqual(run("build_board.py", sample, "--out", out).returncode, 0)
            self.assertEqual(run("build_board.py", sample, "--out", out).returncode, 1)
            self.assertEqual(run("build_board.py", sample, "--out", ROOT / "x.html").returncode, 1)
            self.assertFalse((ROOT / "x.html").exists())

    def test_block_extra_private_fields(self):
        for field, value in (("raw_chat", "private"), ("gaps", "bad"), ("id", []),
                             ("evidence", 42), ("reasons", {"depth": {"raw": "text"}})):
            report = deepcopy(self.demo["report"])
            report["contacts"][0][field] = value
            self.assertTrue(check_report(report))
        report = deepcopy(self.demo["report"])
        report["pending"] = [None]
        self.assertTrue(check_report(report))

    def test_private_chat_cannot_be_reassigned(self):
        c = deepcopy(self.demo["report"]["contacts"][0])
        c["evidence"][0]["chat"] = c["id"]
        c["id"] = "demo-another"
        errors, count, _ = check_evidence({"contacts": [c]}, self.chats)
        self.assertTrue(errors)
        self.assertEqual(count, 0)

    def test_txt_body_or_made_up_id(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "test.txt"
            f.write_bytes("2026-01-03 09:00 我\n请在 2026-01-05 19:30 到\n".encode())
            chat = load_chat(f)
        for item in [{"time": "2026-01-05 19:30"}, {"time": "2026-01-03 09:00", "message_id": "fake"}]:
            c = {"name": "test", "id": "name:test", "evidence": [item]}
            errors, count, _ = check_evidence({"contacts": [c]}, [chat])
            self.assertTrue(errors)
            self.assertEqual(count, 0)

    def test_private_scan(self):
        self.assertEqual(scan(ROOT), [])
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("a.md", "wx" + "id_abcd1234"), ("聊天记录.json", "{}"), ("b.html", 'id="embedded-report">{}<'), ("c.txt", "")):
                (Path(folder) / name).write_text(text, encoding="utf-8")
            self.assertEqual(len(scan(Path(folder))), 4)


if __name__ == "__main__":
    unittest.main()
