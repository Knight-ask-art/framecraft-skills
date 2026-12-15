"""Exercise the public line-art CLI, without images or an external model."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/clean-concept-lineart/scripts/layout_kb.py"


class LayoutRetrieval(unittest.TestCase):
    def retrieve(self, setting, *args, mode="environment", case="new", family="new"):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "retrieve", "--mode", mode,
             "--setting", setting, "--case", case, "--family", family, *args],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["generation_inputs"], [])
        self.assertFalse(data["visual_acceptance"])
        return data

    @staticmethod
    def cards(data, mode="environment"):
        return {card["id"] for card in data["rules_by_mode"][mode]}

    def test_courtyard_scale_is_not_a_machine(self):
        data = self.retrieve("architecture", "--tags", "stairs", "placement", "support",
                             "scale", "gaze", "interaction", mode="scene",
                             case="new-courtyard", family="new-courtyard")
        self.assertIn("S25-04", self.cards(data, "scene"))
        self.assertIn("E25-04", self.cards(data))
        self.assertNotIn("E25-06", self.cards(data))
        mixed = self.retrieve("architecture", "--tags", "机械")
        self.assertTrue({"E25-04", "E25-06"} <= self.cards(mixed))

    def test_no_tags_still_routes_to_the_setting(self):
        data = self.retrieve("natural")
        self.assertEqual(data["tags"], [])
        self.assertTrue({"E25-01", "E25-02", "E25-03", "E25-05"} <= self.cards(data))

    def test_fantasy_uses_physical_analogue_in_both_catalogs(self):
        data = self.retrieve("fantasy", "--analog", "industrial", "--tags",
                             "幻想", "楼梯", "透视", mode="scene")
        self.assertIn("M03", {r["id"] for r in data["environment_knowledge"]["rules"]})
        self.assertIn("E25-06", self.cards(data))
        self.assertNotIn("E25-03", self.cards(data))

    def test_incumbent_requires_matching_case_family_and_scene(self):
        for setting, family, expected in [
            ("industrial", "canal-env01", []),
            ("architecture", "other", []),
            ("architecture", "canal-env01", ["incumbent-canal-env01"]),
        ]:
            with self.subTest(setting=setting, family=family):
                data = self.retrieve(setting, case="canal-env01", family=family)
                matches = data["environment_knowledge"]["same_case_comparison"]
                self.assertEqual([item["id"] for item in matches], expected)

    def test_character_walk_remains_independent_of_the_environment(self):
        data = self.retrieve("none", "--tags", "关节", "行走", mode="character")
        self.assertIsNone(data["environment_knowledge"])
        self.assertEqual(set(data["rules_by_mode"]), {"character"})
        self.assertTrue({"C25-03", "C25-05"} <= self.cards(data, "character"))
