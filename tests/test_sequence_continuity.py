"""Sequence boundary regressions. No media or file writes."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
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

    def test_complete_edit_invalid_cut_flags(self):
        base = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
                "shots": [{"id": "a"}, {"id": "b"}]}
        self.check(base, "SEQUENCE_CUT_REASON_MISSING")
        for bad in (None, 0, 1, "true", [], {}):
            doc = json.loads(json.dumps(base))
            doc["shots"][1]["cut_in"] = bad
            self.check(doc, "SEQUENCE_FIELD_TYPE", "SEQUENCE_CUT_REASON_MISSING")
            doc["shots"][1]["cut_reason"] = "接反应"
            self.check(doc, "SEQUENCE_FIELD_TYPE")
        for bad in (None, 0, 1, "true"):
            doc = {"schema_version": "framecraft.sequence/1", "edit_complete": bad,
                   "shots": [{"id": "a"}, {"id": "b"}]}
            self.check(doc, "SEQUENCE_FIELD_TYPE")
        doc = json.loads(json.dumps(base))
        doc["shots"][0]["cut_in"] = None
        diags = self.check(doc, "SEQUENCE_FIELD_TYPE", "SEQUENCE_CUT_REASON_MISSING")
        self.assertEqual(diags[0]["path"], "$.shots[0].cut_in")
        for cut_in, reason, codes in (
            (True, "接反应", ()),
            (False, None, ()),
            (True, None, ("SEQUENCE_CUT_REASON_MISSING",)),
        ):
            doc = json.loads(json.dumps(base))
            doc["shots"][1]["cut_in"] = cut_in
            if reason is not None:
                doc["shots"][1]["cut_reason"] = reason
            self.check(doc, *codes)

    def test_complete_edit_invalid_and_duplicate_shot_ids(self):
        doc = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
               "shots": [{"id": "A", "state_out": {"服装": "干燥"}},
                         {"id": "A", "state_in": {"服装": "湿透"}}]}
        diags = self.check(doc, "SEQUENCE_SHOT_ID_DUPLICATE", "SEQUENCE_CUT_REASON_MISSING")
        self.assertEqual([d["path"] for d in diags],
                         ["$.shots[1].id", "$.shots[1].cut_reason"])
        for bad in (" ", None, [], 0):
            doc = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
                   "shots": [{"id": "A", "state_out": {"服装": "干燥"}},
                             {"id": bad, "state_in": {"服装": "湿透"}}]}
            diags = self.check(doc, "SEQUENCE_SHOT_ID_INVALID", "SEQUENCE_CUT_REASON_MISSING")
            self.assertEqual(diags[0]["path"], "$.shots[1].id")
        doc = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
               "shots": [{"state_out": {"服装": "干燥"}},
                         {"id": "B", "state_in": {"服装": "湿透"}}]}
        diags = self.check(doc, "SEQUENCE_SHOT_ID_INVALID", "SEQUENCE_CUT_REASON_MISSING")
        self.assertEqual(diags[0]["path"], "$.shots[0].id")
        self.check({"schema_version": "framecraft.sequence/1",
                    "shots": [{"id": "A", "state_out": {"服装": "干燥"}},
                              {"id": "A", "state_in": {"服装": "湿透"}}]})

    def test_cut_reason_checked_before_edge_resolution(self):
        doc = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
               "shots": [{"id": "A", "state_out": {"x": 1}},
                         {"id": " ", "cut_in": True, "state_in": {"x": 2}}]}
        diags = self.check(doc, "SEQUENCE_SHOT_ID_INVALID", "SEQUENCE_CUT_REASON_MISSING")
        self.assertEqual([d["path"] for d in diags],
                         ["$.shots[1].id", "$.shots[1].cut_reason"])
        doc = {"schema_version": "framecraft.sequence/1",
               "shots": [{"id": "A", "state_out": {"x": 1}},
                         {"id": "", "cut_in": True, "state_in": {"x": 2}}]}
        self.check(doc, "SEQUENCE_CUT_REASON_MISSING")
        doc = {"schema_version": "framecraft.sequence/1",
               "shots": [{"id": "A", "state_out": {"x": 1}},
                         {"id": "A", "cut_in": True, "state_in": {"x": 2}}]}
        self.check(doc, "SEQUENCE_CUT_REASON_MISSING")

    def test_split_edit_reversed_picture_order(self):
        timeline = [{"id": "p", "shot_id": "A", "in": 0, "out": 2},
                    {"id": "q", "shot_id": "B", "in": 2, "out": 5}]
        doc = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
               "picture_timeline": json.loads(json.dumps(timeline)),
               "audio_timeline": [{"id": "a", "shot_id": "B", "start": 1, "end": 3}],
               "audio_overlap": {"kind": "L-cut", "audio_id": "a",
                                 "from_picture": "q", "to_picture": "p"}}
        diags = self.check(doc, "SEQUENCE_OVERLAP_INVALID")
        self.assertEqual(diags[0]["path"], "$.audio_overlap")
        doc["picture_timeline"] = json.loads(json.dumps(timeline))
        doc["audio_timeline"][0]["shot_id"] = "A"
        doc["audio_overlap"].update(from_picture="p", to_picture="q")
        self.check(doc)
        doc = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
               "picture_timeline": [
                   {"id": "p", "shot_id": "A", "in": 0, "out": 5},
                   {"id": "q", "shot_id": "B", "in": 3, "out": 8}],
               "audio_timeline": [{"id": "a", "shot_id": "A", "start": 4, "end": 6}],
               "audio_overlap": {"kind": "L-cut", "audio_id": "a",
                                 "from_picture": "p", "to_picture": "q"}}
        self.check(doc)
        doc["picture_timeline"] = [
            {"id": "p", "shot_id": "A", "in": 3, "out": 5},
            {"id": "q", "shot_id": "B", "in": 0, "out": 2}]
        self.check(doc, "SEQUENCE_OVERLAP_INVALID")

    def test_identity_missing_attachment_contradiction(self):
        ref = {"reference_id": "r", "role": "other", "claims_identity_binding": True,
               "verified_attached": True, "grounding_status": "missing_attachment"}
        for place, path in (
            ({"references": [json.loads(json.dumps(ref))]}, "$"),
            ({"shots": [{"references": [json.loads(json.dumps(ref))]}]}, "$.shots[0]"),
            ({"shots": [{"shot_spec": {"references": [json.loads(json.dumps(ref))]}}]},
             "$.shots[0].shot_spec"),
        ):
            diags = self.check(place, "SEQUENCE_IDENTITY_UNATTACHED")
            self.assertEqual(diags[0]["path"], path + ".references[0]")
        for ref_patch in (
            dict(verified_attached=True, grounding_status="missing_attachment"),
            dict(verified_attached=False, grounding_status="grounded"),
            dict(verified_attached=False, grounding_status="missing_attachment"),
        ):
            doc = {"references": [dict({"reference_id": "r", "role": "other",
                                        "claims_identity_binding": True}, **ref_patch)]}
            self.check(doc, "SEQUENCE_IDENTITY_UNATTACHED")
        direct = {"reference_id": "r", "role": "other", "verified_attached": True,
                  "grounding_status": "missing_attachment"}
        diags = self.check({"references": [dict(direct)]},
                           "SEQUENCE_REFERENCE_ATTACHMENT_CONFLICT")
        self.assertEqual(diags[0]["path"], "$.references[0]")
        self.assertEqual(api.validate_shot({"references": [dict(direct)]})["diagnostics"], [])
        self.assertEqual(api.validate_reference(direct)["diagnostics"], [])
        unclaimed = {"reference_id": "r", "role": "identity",
                     "verified_attached": False, "grounding_status": "missing_attachment"}
        self.check({"references": [unclaimed]}, "REFERENCE_UNVERIFIED_IDENTITY")

    def test_mixed_event_time_fields(self):
        doc = example()
        cue = doc["audio_timeline"]["events"][0]
        cue.update({"in": 3, "out": 4, "start": 3, "end": 4})
        diags = self.check(doc, "SEQUENCE_TIMELINE_TIME_CONFLICT",
                           "SEQUENCE_OVERLAP_INVALID")
        self.assertEqual(diags[0]["path"], "$.audio_timeline.events[0]")
        doc = example()
        cue = doc["audio_timeline"]["events"][0]
        cue.update({"in": 1, "out": 3, "start": 1, "end": 3})
        self.check(doc, "SEQUENCE_TIMELINE_TIME_CONFLICT")
        doc = example()
        cue = doc["audio_timeline"]["events"][0]
        cue.update({"in": 1, "out": 3, "start": 3, "end": 4})
        self.check(doc, "SEQUENCE_TIMELINE_TIME_CONFLICT")

    def test_duplicate_event_ids_without_overlap(self):
        dup = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
               "picture_timeline": [{"id": "a", "in": 0, "out": 2},
                                    {"id": "a", "in": 2, "out": 4}]}
        diags = self.check(dup, "SEQUENCE_EVENT_ID_DUPLICATE")
        self.assertEqual(diags[0]["path"], "$.picture_timeline[1].id")
        cross = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
                 "picture_timeline": [{"id": "a", "in": 0, "out": 2}],
                 "audio_timeline": {"events": [{"id": "a", "start": 0, "end": 2}]}}
        self.check(cross)
        draft = {"schema_version": "framecraft.sequence/1",
                 "picture_timeline": [{"id": "a", "in": 0, "out": 2},
                                      {"id": "a", "in": 2, "out": 4}]}
        self.check(draft)
        audio = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
                 "audio_timeline": {"events": [{"id": "a", "start": 0, "end": 1},
                                               {"id": "a", "start": 1, "end": 2}]}}
        diags = self.check(audio, "SEQUENCE_EVENT_ID_DUPLICATE")
        self.assertEqual(diags[0]["path"], "$.audio_timeline.events[1].id")

    def test_direction_exception_requires_direction_scope(self):
        doc = {"schema_version": "framecraft.sequence/1", "shots": [
            {"id": "a", "screen_direction": {"axis_id": "x", "axis_side": "left"}},
            {"id": "b", "intentional_exception": True,
             "screen_direction": {"axis_id": "x", "axis_side": "画右"}}]}
        diags = self.check(doc, "SEQUENCE_DIRECTION_FLIP")
        self.assertEqual(diags[0]["path"], "$.shots[1].screen_direction.axis_side")
        doc["shots"][1]["screen_direction"]["intentional_exception"] = True
        self.check(doc)
        doc["shots"][1]["screen_direction"]["intentional_exception"] = 1
        self.check(doc, "SEQUENCE_DIRECTION_FLIP")

    def test_continuity_exception_requires_reason(self):
        base = {"schema_version": "framecraft.sequence/1",
                "shots": [{"id": "a", "state_out": {"p": 1}},
                          {"id": "b", "state_in": {"p": 2}}]}
        doc = dict(base, continuity_exceptions=[{
            "from_shot": "a", "to_shot": "b", "entity": "p",
            "intentional_exception": True}])
        self.check(doc, "SEQUENCE_STATE_JUMP")
        for bad in ("", " ", None, 0):
            doc["continuity_exceptions"][0]["reason"] = bad
            self.check(doc, "SEQUENCE_STATE_JUMP")
        doc["continuity_exceptions"] = [{
            "from_shot": "a", "to_shot": "b", "entity": "p", "reason": "有意断开"}]
        self.check(doc)
        doc = dict(base, state_transitions=[{
            "from_shot": "a", "to_shot": "b", "entity": "p",
            "intentional_exception": True}])
        self.check(doc)
        doc["state_transitions"][0]["intentional_exception"] = False
        self.check(doc, "SEQUENCE_STATE_JUMP")

    def test_cut_reason_metadata_only(self):
        doc = {"schema_version": "framecraft.sequence/1", "edit_complete": True,
               "shots": [{"id": "a"},
                         {"id": "b", "cut_reason": {"id": "K02", "why": "   "}}]}
        self.check(doc, "SEQUENCE_CUT_REASON_MISSING")
        b = doc["shots"][1]
        for bad in ({"id": "K02"}, {"shot_id": "a", "source": "稿"},
                    {"why": 1}, {"reason": ""}, {"description": None},
                    {"motivation": []}):
            b["cut_reason"] = bad
            self.check(doc, "SEQUENCE_CUT_REASON_MISSING")
        for good in ("短句", {"why": "接反应"}, {"reason": "视线落点"},
                     {"description": "切到门口"}, {"motivation": "反应延迟"},
                     {"text": "切到听者反应"}, {"说明": "另一个角色突然起身"},
                     {"理由": "声音先入"}):
            b["cut_reason"] = good
            self.check(doc)
        b["cut_reason"] = ""
        b["cut_motivation"] = "A"
        self.check(doc, "SEQUENCE_CUT_REASON_MISSING")
        b.pop("cut_reason")
        b["cut_motivation"] = {"id": "K02", "shot_id": "a"}
        self.check(doc, "SEQUENCE_CUT_REASON_MISSING")
        b["cut_motivation"] = {"reason": "声音先入"}
        self.check(doc)

    def test_sequence_cli_surrogate_and_utf8(self):
        script = HOME / "scripts/validate_spec.py"

        def run(path, *extra):
            return subprocess.run(
                [sys.executable, "-S", "-B", str(script), "--sequence", str(path), *extra],
                capture_output=True,
            )

        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            invalid = base / "invalid.json"
            invalid.write_bytes(
                b'{"schema_version":"framecraft.sequence/1","shots":'
                b'[{"id":"a","state_out":{"x":"\xff"}}]}')
            result = run(invalid, "--json")
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"Traceback", result.stderr)
            self.assertIn(b"decode", result.stderr)

            surrogate = base / "surrogate.json"
            surrogate.write_bytes(
                b'{"schema_version":"framecraft.sequence/1","shots":['
                b'{"id":"a","state_out":{"\\ud800":0}},'
                b'{"id":"b","state_in":{"\\ud800":1}}]}')
            result = run(surrogate, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)
            stdout = result.stdout.decode("utf-8")
            self.assertIn("\\ud800", stdout)
            report = json.loads(stdout)
            self.assertFalse(report["valid"])
            self.assertEqual([d["code"] for d in report["diagnostics"]],
                             ["SEQUENCE_STATE_JUMP"])
            plain = run(surrogate)
            self.assertEqual(plain.returncode, 1)
            self.assertNotIn(b"Traceback", plain.stderr)
            self.assertIn("SEQUENCE_STATE_JUMP", plain.stdout.decode("utf-8"))

            chinese = base / "中文.json"
            doc = {"schema_version": "framecraft.sequence/1", "shots": [
                {"id": "甲", "state_out": {"服装": "干燥"}},
                {"id": "乙", "state_in": {"服装": "湿透"}}]}
            chinese.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
            result = run(chinese, "--json")
            self.assertEqual(result.returncode, 1)
            stdout = result.stdout.decode("utf-8")
            self.assertIn("服装", stdout)
            report = json.loads(stdout)
            self.assertEqual(report["diagnostics"][0]["code"], "SEQUENCE_STATE_JUMP")
            ok = {"schema_version": "framecraft.sequence/1", "shots": [
                {"id": "甲", "state_out": {"服装": "干燥"}},
                {"id": "乙", "state_in": {"服装": "干燥"}}]}
            chinese.write_text(json.dumps(ok, ensure_ascii=False), encoding="utf-8")
            result = run(chinese, "--json")
            self.assertEqual(result.returncode, 0)
            stdout = result.stdout.decode("utf-8")
            self.assertTrue(json.loads(stdout)["valid"])
            self.assertIn("中文.json", stdout)
