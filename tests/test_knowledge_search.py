"""End-to-end candidate retrieval; no graph approval, rendering or provider calls."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/lighting-design/scripts/knowledge_base.py"


class KnowledgeSearch(unittest.TestCase):
    def search(self, query, *options):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "search", query, "--summary", *options],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        ids = [item["entry"]["id"] for item in data["matches"]]
        self.assertFalse(set(ids).intersection(data["excluded_candidates"]))
        return data, ids

    def test_ambiguous_intent_survives_limit(self):
        data, ids = self.search("光晕", "--limit", "1")
        self.assertEqual(len(ids), 1)
        self.assertEqual(len(data["exact_matches"]), 4)
        self.assertEqual(data["status"], "ambiguous_candidates_only")
        self.assertTrue(data["intent_review_required"])
        resolved, ids = self.search("光晕", "--domain", "medium")
        self.assertEqual(ids, ["medium.relation.volumetric-beam"])
        self.assertFalse(resolved["intent_review_required"])

    def test_exact_filter_is_not_displaced_by_color_hint(self):
        data, ids = self.search("暖色滤镜", "--limit", "1")
        self.assertEqual(ids, ["filter.capture.color-conversion"])
        self.assertEqual(data["exact_matches"], ids)
        _, ids = self.search("暖色", "--limit", "1")
        self.assertEqual(ids, ["appearance.relation.hue-harmony"])

    def test_rejected_light_does_not_outrank_requested_light(self):
        data, ids = self.search("不需要侧逆光，只要柔和窗光")
        self.assertIn("light.relation.side-back-light", data["excluded_candidates"])
        self.assertIn("light.relation.window-field", ids)
        self.assertIn("light.relation.large-soft-source", ids)

    def test_dotted_catalog_id_is_one_negative_term(self):
        data, ids = self.search("without filter.post.bloom, glow")
        self.assertEqual(data["positive_query"], "glow")
        self.assertEqual(data["excluded_candidates"], ["filter.post.bloom"])
        self.assertIn("filter.imaging.halation", ids)

    def test_excluding_film_halation_preserves_digital_bloom(self):
        data, ids = self.search("不要胶片光晕，保留数字泛光")
        self.assertEqual(data["excluded_candidates"], ["filter.imaging.halation"])
        self.assertIn("filter.post.bloom", ids)
