"""Exercise the optional offline preflight through its CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/framecraft/scripts/execution_preflight.py"


class ExecutionPreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.graph = {
            "1": {"class_type": "Loader", "inputs": {"name": "one.safetensors"}},
            "2": {"class_type": "Render", "inputs": {"model": ["1", 0],
                                                     "steps": 12,
                                                     "text": "test"}},
        }
        self.info = {
            "Loader": {"input": {"required": {"name": [["one.safetensors", "two.safetensors"]]}},
                       "output": ["MODEL"], "output_node": False},
            "Render": {"input": {"required": {"model": ["MODEL"], "steps": ["INT", {"min": 1, "max": 20}],
                                               "text": ["STRING"]}}, "output": ["IMAGE"], "output_node": True},
        }

    def call_cli(self, graph=True, info=True):
        workflow = self.root / "graph.json"
        snapshot = self.root / "snapshot.json"
        workflow.write_text(json.dumps(self.graph) if graph is True else graph, encoding="utf-8")
        args = [sys.executable, str(SCRIPT), "--workflow", str(workflow)]
        if info is not None:
            snapshot.write_text(json.dumps(self.info) if info is True else info, encoding="utf-8")
            args += ["--object-info", str(snapshot)]
        source = workflow.read_bytes()
        result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", timeout=15)
        self.assertEqual(workflow.read_bytes(), source)
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode, report["exit_code"])
        for key in ("generation_authorized", "live_execution_checked", "media_quality_verified", "billing_verified"):
            self.assertIs(report[key], False)
        self.assertEqual(report["scope"], "offline_snapshot_checks_only")
        self.assertNotIn("command", report["next_action"])
        return report

    def codes(self, report):
        return {finding["code"] for finding in report["findings"]}

    def test_snapshot_pass_is_not_permission_or_live_run(self):
        report = self.call_cli()
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["findings"], [])
        self.assertTrue(report["next_action"]["requires_approval"])
        self.assertEqual(len(report["evidence"]["workflow_sha256"]), 64)

    def test_no_snapshot_holds(self):
        report = self.call_cli(info=None)
        self.assertEqual(report["status"], "hold")
        self.assertIn("OBJECT_INFO_MISSING", self.codes(report))

    def test_node_required_enum_and_bounds(self):
        self.graph["1"]["inputs"]["name"] = "unavailable"
        self.graph["2"]["inputs"]["steps"] = 21
        del self.graph["2"]["inputs"]["text"]
        self.graph["3"] = {"class_type": "Uninstalled", "inputs": {}}
        report = self.call_cli()
        self.assertEqual(report["status"], "fail")
        self.assertTrue({"ENUM_VALUE_NOT_IN_SNAPSHOT", "NUMERIC_BOUND_VIOLATED",
                         "REQUIRED_INPUT_MISSING", "NODE_TYPE_NOT_IN_SNAPSHOT"} <= self.codes(report))

    def test_link_errors_even_without_snapshot(self):
        self.graph["2"]["inputs"]["model"] = ["404", 0]
        report = self.call_cli(info=None)
        self.assertEqual(report["status"], "fail")
        self.assertIn("LINK_SOURCE_MISSING", self.codes(report))
        self.graph["2"]["inputs"]["model"] = ["1", 1]
        self.assertIn("LINK_OUTPUT_INDEX_INVALID", self.codes(self.call_cli()))

    def test_cycle_rejected(self):
        self.graph["1"]["inputs"]["extra"] = ["2", 0]
        self.assertIn("GRAPH_CYCLE", self.codes(self.call_cli()))

    def test_incomplete_metadata_holds(self):
        del self.info["Loader"]["output"]
        report = self.call_cli()
        self.assertEqual(report["status"], "hold")
        self.assertIn("LINK_OUTPUT_SCHEMA_UNKNOWN", self.codes(report))

    def test_wrong_literal_type_and_ambiguous_array(self):
        self.graph["2"]["inputs"]["steps"] = True
        self.assertIn("LITERAL_INPUT_TYPE_MISMATCH", self.codes(self.call_cli()))
        self.graph["2"]["inputs"]["steps"] = [True, False]
        report = self.call_cli()
        self.assertEqual(report["status"], "hold")
        self.assertIn("ARRAY_INPUT_UNVERIFIED", self.codes(report))

    def test_combo_and_unknown_type(self):
        self.info["Loader"]["input"]["required"]["name"] = ["COMBO", {"options": ["one.safetensors"]}]
        self.assertEqual(self.call_cli()["status"], "pass")
        self.info["Loader"]["input"]["required"]["name"] = ["COMBO", {}]
        self.assertEqual(self.call_cli()["status"], "hold")
        self.info["Loader"]["input"]["required"]["name"] = ["CUSTOM"]
        self.assertEqual(self.call_cli()["status"], "hold")

    def test_linked_combo_missing_options_holds(self):
        self.info["Loader"]["output"] = ["COMBO"]
        self.info["Render"]["input"]["required"]["model"] = ["COMBO"]
        report = self.call_cli()
        self.assertEqual(report["status"], "hold")
        self.assertIn("LINKED_ENUM_VALUE_UNKNOWN", self.codes(report))

    def test_malformed_enums_hold_even_if_scalar_matches(self):
        for bad in ([1, 2], {"model": "one.safetensors"}):
            with self.subTest(bad=bad):
                self.info["Loader"]["input"]["required"]["name"] = [["one.safetensors", bad]]
                report = self.call_cli()
                self.assertEqual(report["status"], "hold")
                self.assertIn("ENUM_OPTIONS_MALFORMED", self.codes(report))

    def test_linked_enum_values_hold_even_with_options(self):
        self.info["Loader"]["output"] = ["COMBO"]
        self.info["Render"]["input"]["required"]["model"] = ["COMBO", {"options": ["one.safetensors"]}]
        report = self.call_cli()
        self.assertEqual(report["status"], "hold")
        self.assertIn("LINKED_ENUM_VALUE_UNKNOWN", self.codes(report))

    def test_invalid_data(self):
        for raw in ('{"nodes":[],"links":[]}', '{"1":{},"1":{}}',
                    '{"x": NaN}', '{"x": 1e999}', '[]'):
            with self.subTest(raw=raw):
                self.assertEqual(self.call_cli(graph=raw)["status"], "invalid")
        self.assertEqual(self.call_cli(info='[]')["status"], "invalid")
        self.assertEqual(self.call_cli(info='{"A":{},"A":{}}')["status"], "invalid")

    def test_output_node_required(self):
        self.info["Render"]["output_node"] = False
        report = self.call_cli()
        self.assertEqual(report["status"], "fail")
        self.assertIn("NO_OUTPUT_NODE_IN_GRAPH", self.codes(report))
        del self.info["Render"]["output_node"]
        report = self.call_cli()
        self.assertEqual(report["status"], "hold")
        self.assertIn("OUTPUT_NODE_UNVERIFIED", self.codes(report))

    def test_repeated_required_checks_bound_findings(self):
        self.graph = {str(i): {"class_type": "Render", "inputs": {}} for i in range(100)}
        self.info["Render"]["input"]["required"] = {str(i): ["STRING"] for i in range(100)}
        report = self.call_cli()
        self.assertEqual(report["status"], "hold")
        self.assertEqual(self.codes(report), {"INSPECTION_LIMIT_EXCEEDED"})
        self.assertLessEqual(len(report["findings"]), 1000)

    def test_repeated_enum_checks_bound_work(self):
        self.graph = {str(i): {"class_type": "Render", "inputs": {"name": "a"}} for i in range(100)}
        self.info["Render"]["input"]["required"] = {"name": [["a"] * 1000]}
        report = self.call_cli()
        self.assertEqual(report["status"], "hold")
        self.assertEqual(self.codes(report), {"INSPECTION_LIMIT_EXCEEDED"})

    def test_long_identifiers_truncated(self):
        key = "x" * 2000
        self.graph = {key: {"class_type": "Render", "inputs": {}}}
        self.info["Render"]["input"]["required"] = {key: ["STRING"]}
        report = self.call_cli()
        row = report["findings"][0]
        self.assertTrue(row["node_truncated"])
        self.assertTrue(row["input_truncated"])
        self.assertLessEqual(len(row["node"]), 128)
        self.assertLessEqual(len(row["input"]), 128)

    def test_size_limit(self):
        report = self.call_cli(graph=" " * (32 * 1024 * 1024 + 1))
        self.assertEqual(report["status"], "invalid")
        self.assertIn("INPUT_READ_OR_PARSE_FAILED", self.codes(report))

    def test_input_value_not_echoed(self):
        self.graph["1"]["inputs"]["name"] = "secret-value-not-a-model"
        self.assertNotIn("secret-value-not-a-model", json.dumps(self.call_cli()))


if __name__ == "__main__":
    unittest.main()
