"""Check the blank record's safe defaults and shape, not generation quality."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RenderExperimentTemplate(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "skills/framecraft/assets/render-experiment.example.json"
        self.record = json.loads(self.path.read_text(encoding="utf-8"))

    def test_empty_plan_grants_no_permission_or_evidence(self):
        r = self.record
        self.assertEqual(r["schema"], "framecraft.render-experiment/v1")
        self.assertEqual(r["status"], "planned")
        self.assertEqual(r["evidence_layer"], "unknown")
        self.assertIsNone(r["plan_frozen_at"])
        self.assertEqual(r["authorization"]["status"], "not_granted")
        self.assertIsNone(r["authorization"]["max_submissions"])
        self.assertFalse(r["budget"]["automatic_retry"])
        self.assertEqual(r["attempts"], [])
        self.assertEqual(r["blind_review"]["comparisons"], [])
        self.assertEqual(r["blind_review"]["status"], "not_run")
        self.assertEqual(r["result"]["conclusion"], "unknown")
        for key in ("usable_counts", "attempt_counts", "cost_per_usable_output"):
            self.assertIsNone(r["result"][key])

    def test_groups_and_attempt_shape(self):
        r = self.record
        self.assertEqual([arm["id"] for arm in r["arms"]],
                         ["direct", "original_framecraft", "candidate"])
        for arm in r["arms"]:
            self.assertIsNone(arm["revision"])
            self.assertIsNone(arm["prompt_sha256"])
        self.assertEqual(r["common"]["input_assets"], [])
        self.assertEqual(r["common"]["seed_support"], "unknown")
        self.assertEqual(r["common"]["matched_seeds"], [])
        self.assertIsNone(r["common"]["model_version"])
        row = r["attempt_row_example"]
        self.assertEqual(row["status"], "not_run")
        self.assertEqual(row["usability"], "unknown")
        self.assertEqual(row["output_assets"], [])
        for key in ("task_id", "submitted_prompt_sha256", "anonymous_id", "seed"):
            self.assertIsNone(row[key])

    def test_unknown_cost_not_zero_and_two_units_distinct(self):
        totals, row = self.record["budget"], self.record["attempt_row_example"]
        for bucket, unit in (("compute_credits", "unit"), ("wallet", "currency")):
            for key in (unit, "ceiling", "estimated", "actual_total", "evidence"):
                self.assertIsNone(totals[bucket][key], (bucket, key))
            for key in (unit, "estimated", "actual", "evidence"):
                self.assertIsNone(row[bucket][key], (bucket, key))
        self.assertNotIn("currency", row["compute_credits"])
        self.assertNotIn("unit", row["wallet"])


if __name__ == "__main__":
    unittest.main()
