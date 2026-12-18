"""Sequence boundary regressions. No media or file writes."""
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "skills/framecraft"
spec = importlib.util.spec_from_file_location("seq_validation", HOME / "scripts/validate_spec.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def example():
    doc = (HOME / "references/sequence-checks.md").read_text(encoding="utf-8")
    return json.loads(doc.split("~~~json\n", 1)[1].split("~~~", 1)[0])


def pair(old, new):
    return {"schema_version": "framecraft.sequence/1",
            "shots": [{"id": "a", "state_out": old}, {"id": "b", "state_in": new}]}


class SequenceTests(unittest.TestCase):
    def check(self, doc, *codes):
        original = json.dumps(doc, ensure_ascii=False)
        report = api.validate_document("sequence", doc, source="memory")
        self.assertEqual([d["code"] for d in report["diagnostics"]], list(codes), report)
        self.assertEqual(report["valid"], not report["errors"])
        self.assertEqual(original, json.dumps(doc, ensure_ascii=False))
        for d in report["diagnostics"]:
            self.assertEqual((d["kind"], d["source"]), ("sequence", "memory"))
            self.assertEqual(d["severity"], "warning" if d["code"] == "REFERENCE_UNVERIFIED_IDENTITY" else "error")
        return report["diagnostics"]

    def test_sparse_and_long_take(self):
        self.check({"schema_version": "framecraft.sequence/1"})
        self.check({"shots": [{"id": "A", "beat_ids": ["静", "动"]}], "edit_complete": True})
        for old, new in (("未定", "cut"), ([], {}), ({"a": 1}, {"A": 2}),
                         ({"a": None}, {"a": 0}), ({"a": 1}, {"a": 1.0}),
                         ({"a": {"x": 1}}, {"a": {"y": 2}})):
            self.check(pair(old, new))

    def test_exact_transition(self):
        doc = pair({"衣": {"袖": [True]}}, {"衣": {"袖": [1]}})
        code = "SEQUENCE_STATE_JUMP"
        self.assertEqual(self.check(doc, code)[0]["path"], '$.shots[1].state_in["衣"]["袖"]')
        change = dict(from_shot="a", to_shot="b", entity={"id": "衣"}, attribute="袖",
                      cause="扯破", before=[True], after=[1])
        doc["state_transitions"] = [change]
        self.check(doc)
        for patch in (dict(from_shot="b"), dict(to_shot="a"), dict(entity="衣2"),
                      dict(attribute="领"), dict(before=[1]), dict(after=[True]),
                      dict(cause=" ", intentional_exception=1)):
            self.check(dict(doc, state_transitions=[dict(change, **patch)]), code)

    def test_exception_scope(self):
        doc = pair({"a": False, "b": 0}, {"a": 0, "b": False})
        code = "SEQUENCE_STATE_JUMP"
        self.check(doc, code, code)
        row = dict(from_shot="a", to_shot="b", entity="a", reason="跳时")
        doc["continuity_exceptions"] = [row]
        self.assertEqual(self.check(doc, code)[0]["entity"], "b")
        doc["state_transitions"] = [dict(row, entity="b", intentional_exception=True)]
        self.check(doc)

    def test_nonadjacent_and_uncertain(self):
        for middle in (None, {"id": "c"}, {"id": "a"}):
            doc = pair({"p": 1}, {"p": 2})
            doc["shots"].insert(1, middle)
            self.check(doc)
        for change in (dict(continuous=False), dict(scene_id="other"), dict(id="a")):
            doc = pair({"p": 1}, {"p": 2})
            doc["shots"][1].update(change)
            self.check(doc)

    def test_axis_and_projection(self):
        doc = pair({}, {})
        a, b = doc["shots"]
        x = a["screen_direction"] = dict(axis_id="line", entity="乙", axis_side="左", screen_side="right")
        y = b["screen_direction"] = dict(x, axis_side="left", screen_side="画左")
        code = "SEQUENCE_DIRECTION_FLIP"
        self.assertEqual(self.check(doc, code)[0]["path"], "$.shots[1].screen_direction.screen_side")
        y["entity"] = "甲"
        self.check(doc)
        y.update(axis_side="右", intentional_exception=1)
        self.check(doc, code)
        y["intentional_exception"] = True
        self.check(doc)
        y.update(axis_id="new", intentional_exception=False)
        self.check(doc)
        b["screen_direction"] = "father_left_daughter_right"
        self.check(doc)

    def test_cut_scope(self):
        doc = pair({}, {})
        self.check(doc)
        b = doc["shots"][1]
        b.update(cut_in=True, continuous=False)
        for reason in (None, "", "  ", {}, {"why": False}, {"why": " "}):
            b["cut_reason"] = reason
            self.check(doc, "SEQUENCE_CUT_REASON_MISSING")
        for reason in ("reaction", {"why": "拒绝接话"}):
            b["cut_reason"] = reason
            self.check(doc)
        b.clear()
        b.update(id="b")
        doc["edit_complete"] = True
        self.check(doc, "SEQUENCE_CUT_REASON_MISSING")
        b["cut_in"] = False
        self.check(doc)

    def test_identity_scope_and_no_duplicate(self):
        ref = {"role": "other", "claims_identity_binding": True, "verified_attached": False}
        for place, path in (({"references": [ref]}, "$"),
                            ({"shots": [{"references": [ref]}]}, "$.shots[0]"),
                            ({"shots": [{"shot_spec": {"references": [ref]}}]}, "$.shots[0].shot_spec")):
            d = self.check(place, "SEQUENCE_IDENTITY_UNATTACHED")
            self.assertEqual(d[0]["path"], path + ".references[0]")
        self.assertTrue(api.validate_shot({"references": [ref]})["valid"])
        self.assertTrue(api.validate_reference(ref)["valid"])
        self.check({"references": [dict(ref, verified_attached=True), dict(ref, claims_identity_binding=1)]})
        for item in (dict(role="identity", verified_attached=False), dict(ref, verified_attached=0)):
            self.check({"references": [item]}, "REFERENCE_UNVERIFIED_IDENTITY")

    def test_tracks(self):
        self.check(example())
        for bad in (False, True, "", None, [], {}, float("inf")):
            self.check({"picture_timeline": [{"in": bad}]}, "SEQUENCE_TIME_INVALID")
        self.check({"audio_timeline": {"events": [{"start": 3, "end": 2}]}}, "SEQUENCE_TIME_REVERSED")
        self.check({"audio_timeline": [{"in": "尾音", "out": "门响"}, {"in": 2, "out": 2}]})
        for doc in ({"audio_overlap": 1}, {"picture_timeline": {"events": {}}},
                    {"audio_timeline": [False]}, {"audio_timeline": {"overlaps": True}}):
            self.check(doc, "SEQUENCE_FIELD_TYPE")

    def test_split_edits(self):
        doc = example()
        cue = doc["audio_timeline"]["events"][0]
        row = doc.pop("audio_overlap")
        doc["audio_timeline"]["overlaps"] = [row]
        code = "SEQUENCE_OVERLAP_INVALID"
        self.check(doc)
        row["kind"] = "声先入"
        self.check(doc, code)
        cue["shot_id"] = "乙"
        self.check(doc)
        cue["start"] = 2
        self.check(doc, code)
        cue["start"] = 1
        row["audio_id"] = "missing"
        self.check(doc, code)
        doc["edit_complete"] = False
        self.check(doc)
        row["kind"] = "bed"
        self.check(doc)

    def test_concurrent_j_l_and_silence(self):
        doc = example()
        cue = doc["audio_timeline"]["events"][0]
        doc["audio_timeline"]["events"].append(dict(cue, id="b", shot_id="乙"))
        row = doc["audio_overlap"]
        doc["audio_overlap"] = [row, dict(row, kind="J-cut", audio_id="b")]
        self.check(doc)
        doc["audio_timeline"] = []
        doc["audio_overlap"] = []
        self.check(doc)

    def test_nested_shot_checks_survive(self):
        self.check({"shots": [{"shot_spec": {"required_text": [" "]}}]}, "REQUIRED_TEXT_EMPTY")
