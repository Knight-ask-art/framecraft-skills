"""Offline tests of reference retrieval, separate from creative quality evaluation."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/framecraft/scripts/cinema.py"
spec = importlib.util.spec_from_file_location("cinema", SCRIPT)
cinema = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cinema)
ROWS = json.loads(cinema.INDEX.read_text(encoding="utf-8"))


class Cinema(unittest.TestCase):
    def query(self, group, *words):
        return list(cinema.search(ROWS, group, words))

    def test_intent_and_acting_cannot_emit_a_recipe(self):
        questions = [r for r in ROWS if r["group"] in ("意图", "表演")]
        self.assertEqual(len(questions), 28)
        for row in questions:
            result = self.query(row["group"], row["name"])[0]
            self.assertEqual(set(result), {"name", "question"})
            self.assertTrue(result["question"].endswith("？"))
            self.assertNotRegex(result["question"], r"仰拍|俯拍|广角|特写|缓推|手持|浅景深|[0-9]+mm|\+")
        self.assertEqual(self.query("意图", "压迫感")[0]["name"], "压迫 / 威胁")

    def test_no_reverse_mapping_from_mood_or_unknown(self):
        for row in ROWS:
            if row["group"] in ("机位", "构图", "布光", "运镜"):
                self.assertNotRegex(row["note"], r"默认|一律|永远")
        for group in ("机位", "构图", "布光", "运镜"):
            for mood in ("压迫感", "孤独", "威胁"):
                self.assertEqual(self.query(group, mood), [])
        self.assertEqual(self.query("环境", "不在目录的月球车站"), [])
        self.assertEqual(self.query("环境", "夜景", "白天"), [])

    def test_distinct_evidence_types(self):
        scene = self.query("环境", "阴天", "森林")
        self.assertIn("mossy_forest", {s["id"] for s in scene})
        self.assertTrue(all("阴天" in s["labels"] for s in scene))
        self.assertTrue(self.query("环境", "摄影棚", "室内"))
        self.assertIn("cobblestone_street_night", {s["id"] for s in self.query("环境", "夜景", "街道", "城市")})
        self.assertTrue(self.query("剧照", "双人", "对峙")[0]["preview"].startswith(cinema.FILM))
        self.assertIn("possible_effect", self.query("布光", "窗光")[0])
        self.assertNotIn("observed", self.query("环境", "abandoned_garage")[0])

    def test_offline_cli_and_credits(self):
        data = subprocess.check_output([sys.executable, "-B", str(SCRIPT), "环境", "车库", "室内", "--limit", "1"])
        self.assertEqual(json.loads(data)["matches"][0]["source"], "Poly Haven")
        self.assertIn("2026 Ethan", (cinema.INDEX.parent / "film-creation-LICENSE.txt").read_text(encoding="utf-8"))
        self.assertEqual(len({r["source"] for r in ROWS if r["group"] == "环境"}), 1004)
