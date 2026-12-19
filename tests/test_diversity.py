"""Checks for portfolio review. Fixtures are synthetic reviewer records."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "benchmarks/diversity/review.py"
spec = importlib.util.spec_from_file_location("portfolio_review", SCRIPT)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class Diversity(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = review.template("text", False)
        self.data.update(arm="A", conditions="same", reviewer="fixture")
        self.rows = {r["id"]: r for r in self.data["rows"]}
        for key in ("D01", "D04", "D08"):
            self.rows[key].update(status="通过", prompt="平视中景，手停在半空。", reason="模拟",
                                  choices=[["机位", "平视", "待查", "平视中景"],
                                           ["表演", "停手", "套用", "悬停"]])

    def cli(self, *args, ok=True):
        run = subprocess.run([sys.executable, "-B", str(SCRIPT), *args], cwd=self.root,
                             capture_output=True, encoding="utf8")
        self.assertEqual(run.returncode, 0 if ok else 2, run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        return run.stdout

    def save(self, name):
        (self.root / name).write_text(json.dumps(self.data), encoding="utf8")

    def result(self):
        return review.report(self.data, review.validate(self.data, self.root, False), False)

    def test_inventory_frozen_and_holdout_separate(self):
        self.assertEqual(hashlib.sha256(review.CASES.read_bytes()).hexdigest(),
                         "afcd5db0bde50485091182dfc49d0d03797ea253e1708ec7243f777f2f4ef881")
        self.assertEqual(len(self.rows), 26)
        self.assertEqual(len(review.suite(True)[0]), 4)
        self.assertEqual(self.cli("brief", "H01", ok=False), "")
        self.assertEqual(self.cli("brief", "H01", "--holdout").strip(), review.suite(True)[0]["H01"][1])
        self.cli("init", "record.json", "--layer", "text")
        self.cli("init", "record.json", "--layer", "image", ok=False)
        self.assertEqual(review.read(self.root / "record.json")["layer"], "text")

    def test_requested_repeat_and_series_are_protected(self):
        for key in ("D01", "D04"):
            self.rows[key]["choices"][0][2] = "指定"
        self.rows["K1"].update(status="失败", reason="换脸", prompt="平视中景，手停在半空。")
        self.rows["K1"]["locks"]["身份"] = "失败"
        report = self.result()
        group = report["全部提交排查"]
        self.assertEqual(group["跨维组合线索"], [])
        self.assertEqual(group["重复选择"][0]["排除指定后"], 1)
        self.assertFalse(group["重复选择"][0]["复核"])
        self.assertEqual(report["系列逐镜核验"]["K"]["K1"]["status"], "失败")
        self.assertNotIn("K1", report["字面重复线索"][0]["题号"])
        self.rows["K1"]["status"] = "通过"
        with self.assertRaises(ValueError):
            self.result()

    def test_common_pass_only_and_full_diagnostics(self):
        self.save("a.json")
        self.data["arm"] = "B"
        self.rows["D04"]["status"] = "待验"
        self.rows["D08"]["status"] = "失败"
        self.save("b.json")
        result = json.loads(self.cli("report", "a.json", "b.json"))
        for arm in ("A", "B"):
            self.assertEqual(result["双方均通过的独立题"][arm]["题号"], ["D01"])
        b = result["分组"][1]
        self.assertEqual(len(b["独立题核验"]["缺失"]), 17)
        self.assertEqual(b["全部提交排查"]["跨维组合线索"][0]["题号"], ["D01", "D04", "D08"])
        self.assertEqual(b["独立题通过后"]["重复选择"], [])
        self.assertIn("手停在半空", [x["片段"] for x in b["字面重复线索"]])
        self.data["conditions"] = "different"
        self.save("c.json")
        self.cli("report", "a.json", "c.json", ok=False)

    def test_invalid_evidence_and_coverage(self):
        choice = self.rows["D01"]["choices"]
        choice.append(choice[0])
        with self.assertRaises(ValueError):
            self.result()
        choice.pop()
        choice[0][3] = ""
        with self.assertRaises(ValueError):
            self.result()
        choice[0][3] = "可见"
        self.data["rows"].pop()
        with self.assertRaises(ValueError):
            self.result()

    def test_media_integrity_is_not_a_visual_verdict(self):
        self.data["layer"] = "image"
        artifact = self.root / "fixture.bin"
        artifact.write_bytes(b"fixture")
        for key in ("D01", "D04", "D08"):
            self.rows[key].update(file=artifact.name, sha256=review.file_hash(artifact))
        self.assertNotIn("字面重复线索", self.result())
        artifact.write_bytes(b"wrong")
        with self.assertRaises(ValueError):
            self.result()
