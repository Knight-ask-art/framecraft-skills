"""End-to-end candidate retrieval; no graph approval, rendering or provider calls."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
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

    def test_public_help_lists_only_supported_knowledge_commands(self):
        for args, code in ((["--help"], 0), ([], 2), (["unknown-command"], 2)):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, "-B", str(SCRIPT), *args],
                    capture_output=True, text=True, encoding="utf-8",
                )
                self.assertEqual(result.returncode, code, result.stderr)
                message = result.stdout + result.stderr
                for cmd in ("validate-catalog", "search", "get", "recipe", "diagnose"):
                    self.assertIn(cmd, message)
                self.assertNotRegex(message, r"\b(?:resolve|apply)\b")
        self.assertNotRegex((SCRIPT.parents[1] / "SKILL.md").read_text(encoding="utf-8"),
                            r"\b(?:resolve|apply)\b")

    def test_legacy_names_inside_a_query_are_search_terms(self):
        for term in ("resolve", "apply"):
            with self.subTest(term=term):
                data, _ = self.search(term)
                self.assertEqual(data["positive_query"], term)

    def test_standalone_graph_commands_report_missing_engine(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = {"图谱.json": b"{}", "selection.json": b"{}", "approval.json": b"{}"}
            for file, data in original.items():
                (root / file).write_bytes(data)
            for cmd, tail in (("resolve", []), ("apply", ["approval.json"])):
                for args in (["图谱.json", "selection.json", *tail], ["--help"], []):
                    with self.subTest(command=cmd, args=args):
                        result = subprocess.run(
                            [sys.executable, "-B", str(SCRIPT), cmd, *args], cwd=root,
                            capture_output=True, text=True, encoding="utf-8",
                        )
                        self.assertEqual(result.returncode, 1)
                        self.assertEqual(result.stdout, "")
                        self.assertNotIn("Traceback", result.stderr)
                        self.assertIn("E_GRAPH_ENGINE_UNAVAILABLE", result.stderr)
                        self.assertIn("已停用", result.stderr)
                        self.assertIn("本运行包不提供图谱编译或审核", result.stderr)
                        self.assertIn("search / get", result.stderr)
                        self.assertIn("diagnose", result.stderr)
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, original)

    def test_chinese_list_retains_the_non_atmospheric_sense_of_mist(self):
        data, ids = self.search("不要雾和烟，只用光学扩散滤镜 mist")
        self.assertEqual(data["excluded_candidates"], ["medium.relation.fog", "medium.relation.smoke"])
        self.assertIn("filter.capture.optical-diffusion", ids)

    def test_film_without_grain_preserves_film_look(self):
        data, ids = self.search("no film grain, cinematic film", "--domain", "filter")
        self.assertIn("filter.imaging.film-grain", data["excluded_candidates"])
        self.assertIn("filter.simulation.film-look", ids)

    def test_no_filters_excludes_filters_not_scene_light(self):
        data, ids = self.search("不要滤镜，光晕")
        self.assertNotIn("filter.post.bloom", ids)
        self.assertNotIn("filter.imaging.halation", ids)
        self.assertIn("light.relation.emissive-surface", ids)
        self.assertIn("medium.relation.volumetric-beam", ids)
        self.assertTrue(data["intent_review_required"])

    def test_incompatible_domain_never_invents_a_material_fallback(self):
        data, ids = self.search("光晕", "--domain", "material")
        self.assertEqual(data["status"], "context_excluded_exact")
        self.assertEqual(ids, [])
        self.assertEqual(len(data["unfiltered_exact_candidates"]), 4)
