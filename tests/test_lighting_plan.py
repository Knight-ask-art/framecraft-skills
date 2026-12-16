"""Exercise light_color CLI contracts with authored state and synthetic file records."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/lighting-design/scripts/light_color.py"


def reference(role):
    return {"id": role, "role": role, "locator": role + ".bin", "use": role + " only"}


def scene():
    return {
        "task_id": "teacup", "mode": "environment", "medium": "photo", "path": "generate",
        "scene": "茶杯", "intent": "保留瓷白", "focus": "杯沿", "style": "自然",
        "protected": ["geometry", "light_field", "shadow_geometry"], "changes": ["color"],
        "references": [], "lights": [],
        "regions": [{"id": "cup", "spatial": "中央", "semantic": "陶瓷", "band": "midtone",
                     "sources": [], "origin": ["material"], "response": "微亮", "value": "高",
                     "color": "白", "transition": "柔和", "anchor": "轮廓", "evidence": "designed"}],
        "appearance": {"adaptation": "明适应", "surround": "米色墙面", "density": "清淡", "look": "通透"},
        "output": {"input_space": "sRGB", "work_space": "sRGB", "target": "sRGB", "transform": "none"},
        "capabilities": {"text": True, "edit": False, "reference": False, "mask": False,
                         "grade": True, "color_management": True, "video": False, "structure": False},
    }


class LightingPlan(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, name, content):
        data = json.dumps(content, ensure_ascii=False).encode("utf-8")
        (self.root / name).write_bytes(data)
        return {"path": name, "sha256": hashlib.sha256(data).hexdigest()}

    def invoke(self, cmd, data, *args, code=0):
        self.write("input.json", data)
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), cmd, str(self.root / "input.json"), *args],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout if cmd == "compile" else json.loads(result.stdout)

    def test_grade_needs_active_reference_not_comparison(self):
        state = dict(scene(), path="grade", references=[reference("source"), reference("tone")])
        plan = self.invoke("plan", state)
        self.assertIsNone(plan["prompt"])
        self.assertEqual(plan["capability_check"]["missing"], ["reference"])
        state["references"][1] = reference("baseline")
        self.assertTrue(self.invoke("plan", state)["capability_check"]["declared_ready"])

    def test_unknown_encoding_cannot_become_ready_by_case_or_spacing(self):
        state = dict(scene(), path="grade", references=[reference("source")])
        state["output"]["input_space"] = " UNKNOWN "
        check = self.invoke("plan", state)["capability_check"]
        self.assertIn("known_input_encoding", check["missing"])
        self.assertFalse(check["declared_ready"])
        state["output"].update(input_space="sRGB", transform="managed", target="未知")
        self.assertFalse(self.invoke("validate", state, code=1)["valid"])
        state["output"]["target"] = "sRGB"
        self.assertTrue(self.invoke("validate", state)["valid"])

    def test_product_output_requires_a_declared_path_not_a_different_label(self):
        state = dict(scene(), path="grade", references=[reference("source")], changes=["output"],
                     scene="青瓷杯主图", intent="只交 sRGB 网店副本，保留批准稿釉色与明暗")
        state["protected"].extend(["intrinsic_color", "color", "value"])
        state["regions"][0].update(color="青瓷绿", anchor="杯沿与釉色")
        state["capabilities"]["color_management"] = False
        state["output"].update(input_space="Display P3", work_space="Display P3")
        self.assertTrue(self.invoke("validate", state)["valid"])
        held = self.invoke("plan", state)
        self.assertFalse(held["capability_check"]["declared_ready"])
        self.assertEqual(held["capability_check"]["missing"], ["confirmed_output_path"])
        self.assertIn("hold", held["grade_order"][-1])
        # Having a tool is not a declaration that it will perform the transform.
        state["capabilities"]["color_management"] = True
        self.assertFalse(self.invoke("plan", state)["capability_check"]["declared_ready"])
        state["output"]["transform"] = "managed"
        managed = self.invoke("plan", state)
        self.assertTrue(managed["capability_check"]["declared_ready"])
        self.assertIn("re-import", managed["grade_order"][-1])
        for plan in (held, managed):
            self.assertEqual(plan["status"], "plan_only")
            self.assertIsNone(plan["prompt"])
            self.assertEqual(plan["protected"], state["protected"])
            self.assertEqual(plan["allowed_changes"], ["output"])
            self.assertEqual(plan["regions"], state["regions"])
            self.assertNotIn("region/luminance color and value control", plan["grade_order"])
            self.assertNotIn("authorized look", plan["grade_order"])
        state["capabilities"]["color_management"] = False
        missing = self.invoke("plan", state)["capability_check"]["missing"]
        self.assertEqual(missing, ["color_management"])

    def test_only_explicit_grade_delivery_checks_the_output_path(self):
        state = dict(scene(), path="grade", references=[reference("source")], changes=["output"])
        state["capabilities"]["color_management"] = False
        state["output"].update(input_space="  sRGB  ", work_space="srgb")
        self.assertTrue(self.invoke("plan", state)["capability_check"]["declared_ready"])
        for fields in ({"transform": "unknown"}, {"work_space": " 未知 "}, {"target": " UNKNOWN "},
                       {"work_space": "Display P3"}, {"target": "Display P3", "transform": "display-referred"}):
            with self.subTest(fields=fields):
                request = dict(state, output={**state["output"], **fields})
                plan = self.invoke("plan", request)
                self.assertEqual(plan["capability_check"]["missing"], ["confirmed_output_path"])
                self.assertEqual(plan["output"], request["output"])
        # An extra, narrow creative permission must not mask a delivery hold
        # or give permission to also adjust the protected tone.
        state["changes"] = ["color", "output"]
        state["protected"].append("value")
        order = " ".join(self.invoke("plan", state)["grade_order"])
        self.assertIn("color relationships", order)
        self.assertNotIn("value", order)
        state["output"]["transform"] = "unknown"
        self.assertIn("hold", self.invoke("plan", state)["grade_order"][-1])
        state["changes"] = ["color"]
        self.assertTrue(self.invoke("plan", state)["capability_check"]["declared_ready"])
        state.update(path="generate", changes=["output"], references=[reference("style")])
        state["capabilities"]["reference"] = True
        draft = self.invoke("plan", state)
        self.assertTrue(draft["capability_check"]["declared_ready"])
        self.assertIn("style only", draft["prompt"])
        self.assertIsNone(draft["grade_order"])

    def test_compile_preserves_viewing_surround(self):
        state = scene()
        prompt = self.invoke("compile", state)
        self.assertIn("Viewing surround: 米色墙面", prompt)
        self.assertIn("Color appearance context: 明适应", prompt)
        state["appearance"]["surround"] = "unknown"
        self.assertNotIn("Viewing surround:", self.invoke("compile", state))

    def test_gate_requires_declared_baseline(self):
        state = dict(scene(), references=[reference("baseline")])
        evidence = {"status": "pass", "evidence": "synthetic record"}
        gates = "L0 L1 L2 L3 L4 L6 C1 C2 C3 C4 C5 E1 E2 E3 E4".split()
        na = {"status": "not_applicable", "evidence": "no file"}
        review = {
            **{k: state[k] for k in ("task_id", "mode", "path", "medium")},
            "state": self.write("state.json", state),
            "candidate": self.write("candidate.bin", "sample"),
            "original": None, "baseline": None, "baseline_approved": False,
            "comparisons": {"original": na, "baseline": na},
            "target": evidence, "gates": dict.fromkeys(gates, evidence), "reviewer": "fixture",
        }
        self.assertEqual(self.invoke("gate", review, code=1)["decision"], "not_eligible")
        review.update(baseline=self.write("baseline.bin", "control"), baseline_approved=True)
        review["comparisons"]["baseline"] = {"status": "equivalent", "evidence": "fixture only"}
        result = self.invoke("gate", review)
        self.assertEqual(result["decision"], "eligible_for_human_approval")
        self.assertEqual(result["visual_validation"], "not_performed")

    def test_affected_tracks_indirect_chain_not_unrelated_lamp(self):
        state = scene()
        light = {"kind": "direct", "position": "左窗", "quality": "柔光", "strength": "弱",
                 "color": "中性", "evidence": "designed"}
        state["lights"] = [dict(light, id="window"), dict(light, id="lamp"),
                           dict(light, id="bounce", kind="indirect", parent="window"),
                           dict(light, id="wall", kind="indirect", parent="bounce")]
        state["regions"][0].update(origin=["lighting"], sources=["wall"])
        changes = self.invoke("affected", state, "window")
        self.assertEqual(changes["lights"], ["window", "bounce", "wall"])
        self.assertEqual(changes["regions"], ["cup"])
