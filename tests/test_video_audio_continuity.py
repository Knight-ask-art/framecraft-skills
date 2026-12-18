"""Offline video/audio checks, no media dependencies."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/framecraft/scripts/validate_spec.py"
spec = importlib.util.spec_from_file_location("av_validation", SCRIPT)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def line(start=0, end=1, speaker="甲", text="停"):
    return dict(start=start, end=end, speaker=speaker, text=text)


class VideoAudioTests(unittest.TestCase):
    def check(self, data, *codes, kind="sequence"):
        before = json.dumps(data)
        result = api.validate_document(kind, data, source="memory")
        self.assertEqual(before, json.dumps(data))
        self.assertEqual(result["valid"], not codes)
        self.assertEqual(result["error_count"], len(codes))
        self.assertEqual([item["code"] for item in result["diagnostics"]], list(codes), result)
        for item in result["diagnostics"]:
            self.assertEqual((item["source"], item["kind"], item["severity"]),
                             ("memory", kind, "error"))
        return result["diagnostics"]

    def test_drafts_and_legacy_markers(self):
        for doc in ({}, {"duration": "暂定", "beats": [{"start": "起句"}]},
                    {"duration_s": None, "dialogue": ["留待定稿", {}, {"text": " "}]},
                    {"events": [{"start": 2}, {"end": "换气"}]},
                    {"audio_timeline": [{"start": 1, "end": 1}]},
                    {"silence_windows": [{"start": "停", "end": "走"}],
                     "sound_cues": [{"kind": "foley", "start": 0, "end": 1}]}):
            self.check(doc)

    def test_time_and_nested_paths(self):
        for kind in ("sequence", "shot"):
            for field in ("beats", "events", "dialogue", "sound_cues", "audio_events",
                          "silence_windows", "full_silence_windows"):
                row = dict(line(), end=2)
                d = self.check({"duration": 1, field: [row]}, "AV_TIME_OUT_OF_RANGE", kind=kind)
                self.assertEqual(d[0]["path"], "$." + field + "[0].end")
                self.check({field: [dict(row, start=2)]}, "AV_EMPTY_INTERVAL", kind=kind)
                self.check({field: [dict(row, start=3)]}, "SEQUENCE_TIME_REVERSED", kind=kind)
        doc = {"shots": [{"duration_s": 1, "shot_spec": {
            "beats": [{"events": [{"in": -0.1, "out": 0.5}]}]}}]}
        d = self.check(doc, "AV_TIME_OUT_OF_RANGE")
        self.assertEqual(d[0]["path"], "$.shots[0].shot_spec.beats[0].events[0].in")
        self.check({"duration": 1, "events": [{"end": 2}]}, "AV_TIME_OUT_OF_RANGE")

    def test_invalid_seconds_and_aliases(self):
        for value in (True, False, float("nan"), float("inf"), -float("inf"), [], {}, ""):
            self.check({"duration_s": value}, "AV_DURATION_INVALID")
            self.check({"events": [{"start": value}]}, "SEQUENCE_TIME_INVALID")
        for bad in (-1, 0):
            self.check({"duration": bad}, "AV_DURATION_INVALID")
        self.check({"duration": 1, "duration_s": 2}, "AV_DURATION_CONFLICT")
        self.check({"shots": [{"duration": 1, "shot_spec": {"duration_s": 2}}]},
                   "AV_DURATION_CONFLICT")
        for row in ({"start": 0, "out": 1}, {"in": 0, "out": 1, "start": 0, "end": 1}):
            self.check({"events": [row]}, "SEQUENCE_TIMELINE_TIME_CONFLICT")
        self.check({"duration_s": 10**400, "events": [{"start": 0.5, "end": 10**400}]})
        self.check({"duration_s": 0.3, "duration": 0.1 + 0.2,
                    "events": [{"in": 0, "out": 0.1 + 0.2}]})

    def test_flags(self):
        for bad in (1, 0, "false", None, [], {}):
            for key in ("no_music", "no_dialogue", "full_silence"):
                self.check({key: bad}, "AV_FLAG_TYPE")
            self.check({"edit_complete": bad}, "AV_FLAG_TYPE", kind="shot")
            for flag in ("muted", "enabled", "audible"):
                self.check({"sound_cues": [{"kind": "score", flag: bad}]}, "AV_FLAG_TYPE")

    def test_bans_and_scope(self):
        for name in ("score", "non_diegetic_music"):
            self.check({"no_music": True, "shots": [{"no_music": False,
                        "shot_spec": {"sound_cues": [{"kind": name}]}}]}, "NO_MUSIC_CONFLICT")
            self.check({"no_music": True, name: [{"start": 0, "end": 1}]}, "NO_MUSIC_CONFLICT")
        self.check({"no_dialogue": True, "dialogue": [line()]}, "NO_DIALOGUE_CONFLICT")
        self.check({"no_dialogue": True, "dialogue": ["一句"]}, "NO_DIALOGUE_CONFLICT")
        self.check({"no_music": True, "no_dialogue": True,
                    "dialogue": [{"text": "  "}], "events": [{"kind": "diegetic_music"},
                    {"kind": "foley"}, {"kind": "score", "enabled": False}]})
        self.check({"no_music": True, "dialogue": [line()]})
        self.check({"no_dialogue": True, "audio_events": [{"type": "score"}]})

    def test_silence(self):
        for field in ("full_silence_windows", "silence_windows"):
            doc = {field: [{"in": 1, "out": 2}]}
            for name in ("score", "foley", "room_tone", "ambience", "reverb", "breath"):
                cue = {"kind": name, "start": 0, "end": 3}
                d = self.check(dict(doc, audio_timeline={"events": [cue]}), "FULL_SILENCE_CONFLICT")
                self.assertEqual(d[0]["counterpart_path"], "$." + field + "[0]")
                self.check(dict(doc, sound_cues=[dict(cue, end=1), dict(cue, start=2),
                                                dict(cue, muted=True), dict(cue, audible=False)]))
            self.check(dict(doc, dialogue=[line(1, 2)]), "FULL_SILENCE_CONFLICT")
            self.check(dict(doc, events=[{"start": 1, "end": 2, "kind": "gesture"}]))
        self.check({"full_silence": True, "events": [{"audible": True}]}, "FULL_SILENCE_CONFLICT")

    def test_selective_windows(self):
        doc = {"silence_windows": [{"mode": "no_music", "start": 0, "end": 1}],
               "dialogue": [line()], "sound_cues": [{"kind": "score", "start": 0, "end": 1}]}
        self.check(doc, "NO_MUSIC_CONFLICT")
        doc["silence_windows"][0]["mode"] = "no_dialogue"
        self.check(doc, "NO_DIALOGUE_CONFLICT")
        doc["silence_windows"][0]["mode"] = "unknown"
        self.check(doc)

    def test_speaker_and_draft(self):
        for speaker in (None, False, 1, " ", [], {}, {"id": " "}):
            self.check({"dialogue": [line(speaker=speaker)]}, "DIALOGUE_SPEAKER_MISSING")
        self.check({"dialogue": [{"text": "走"}]}, "DIALOGUE_SPEAKER_MISSING")
        self.check({"edit_complete": True, "shots": [{"id": "a", "shot_spec": {
            "dialogue": ["走"]}}]}, "DIALOGUE_SPEAKER_MISSING")
        self.check({"events": [{"kind": "dialogue"}]})
        self.check({"edit_complete": True, "events": [{"kind": "dialogue"}]},
                   "DIALOGUE_SPEAKER_MISSING")

    def test_independent_voices_and_mirrors(self):
        self.check({"dialogue": [line(0, 0.1 + 0.2), line(0.3, 1), line(speaker="乙")]})
        self.check({"dialogue": [line(0, 3), line(1, 2, {"id": "甲"}, "走")]},
                   "DIALOGUE_SPEAKER_OVERLAP")
        self.check({"audio_timeline": [dict(line(), kind="dialogue")],
                    "dialogue": [line(0.5, 2)]}, "DIALOGUE_SPEAKER_OVERLAP")
        self.check({"dialogue": [dict(line(), id="l")],
                    "audio_timeline": [dict(line(), id="l", kind="dialogue")]})
        self.check({"dialogue": [dict(line(), utterance_id="x"),
                                 dict(line(0.5, 2), utterance_id="x")]})
        self.check({"dialogue": [line(1, 2), line(0, 4), line(3, 4)]},
                   "DIALOGUE_SPEAKER_OVERLAP", "DIALOGUE_SPEAKER_OVERLAP")

    def test_separate_clocks(self):
        self.check({"duration_s": 3, "full_silence_windows": [{"start": 0, "end": 1}],
                    "shots": [{"dialogue": [line()]}, {"dialogue": [line()]}]})
        self.check({"shots": [{"dialogue": [line()], "shot_spec": {
            "full_silence_windows": [{"start": 0, "end": 1}]}}]}, "FULL_SILENCE_CONFLICT")
        self.check({"duration": 3, "shots": [{"id": "a", "duration_s": 1}],
                    "audio_timeline": [{"shot_id": "a", "start": 0.5, "end": 2}]})

    def test_frame_bindings(self):
        for role in ("first_frame", "last_frame"):
            for key in ("claims_frame_binding", "start_frame_bound", "end_frame_bound"):
                for missing in ({"verified_attached": False}, {"grounding_status": "missing_attachment"},
                                {"verified_attached": True, "grounding_status": "missing_attachment"}):
                    doc = {"references": [{"role": role, key: True, **missing}]}
                    for obj in (doc, {"shots": [doc]}, {"shots": [{"shot_spec": doc}]}):
                        self.check(obj, "FRAME_BINDING_UNATTACHED")
                    self.check(doc, "FRAME_BINDING_UNATTACHED", kind="shot")
                self.check({"references": [{"role": role, key: True}]})
                self.check({"references": [{"role": role, key: 1}]}, "AV_FLAG_TYPE")
            self.check({"references": [{"role": role, "verified_attached": 0}]}, "AV_FLAG_TYPE")
            self.check({"references": [{"role": role, "verified_attached": False}]})
        self.check({"references": [{"role": "style", "verified_attached": False,
                                     "claims_frame_binding": True}]})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "交接.json"

            def run(flag, *args):
                result = subprocess.run([sys.executable, "-S", "-B", str(SCRIPT), flag,
                                         str(path), *args], capture_output=True, timeout=30)
                self.assertNotIn(b"Traceback", result.stderr)
                return result.returncode, result.stdout.decode("utf-8")

            path.write_bytes(b'{}')
            self.assertEqual(run("--shot", "--json")[0], 0)
            bad = {"references": {"\ud800": {"role": "first_frame", "claims_frame_binding": True,
                                             "verified_attached": False}}}
            path.write_bytes(json.dumps(bad).encode())
            for flag in ("--shot", "--sequence"):
                code, out = run(flag, "--json")
                self.assertEqual(code, 1)
                self.assertIn("\\ud800", out)
                self.assertEqual(json.loads(out)["errors"][0]["code"], "FRAME_BINDING_UNATTACHED")
                code, out = run(flag)
                self.assertEqual(code, 1)
                self.assertIn("\\ud800", out)
            path.write_bytes(b'{"duration_s":NaN}')
            self.assertEqual(run("--sequence", "--json")[0], 1)
            path.write_bytes(b'\xff')
            self.assertEqual(run("--shot")[0], 2)

    def test_silence_window_metadata_preserves_default(self):
        cue = {"kind": "foley", "start": 0, "end": 1}
        for meta in ({"type": "silence"}, {"kind": "window"}, {"scope": "shot"}):
            doc = {"silence_windows": [{"start": 0, "end": 1, **meta}], "sound_cues": [cue]}
            for kind in ("sequence", "shot"):
                self.check(doc, "FULL_SILENCE_CONFLICT", kind=kind)
        doc = {"silence_windows": [{"start": 0, "end": 1, "type": "silence", "mode": "no_music"}],
               "sound_cues": [cue, {"kind": "score", "start": 0, "end": 1}]}
        self.check(doc, "NO_MUSIC_CONFLICT")
        self.check({"silence_windows": [{"start": 0, "end": 1, "scope": "no_music"}],
                    "sound_cues": [cue]})

    def test_utterance_id_does_not_hide_different_lines(self):
        doc = {"dialogue": [
            {"utterance_id": "u1", "speaker": "甲", "text": "停下。", "start": 0, "end": 1},
            {"utterance_id": "u1", "speaker": "甲", "text": "继续。", "start": 0, "end": 1},
        ]}
        for kind in ("sequence", "shot"):
            self.check(doc, "DIALOGUE_SPEAKER_OVERLAP", kind=kind)
        same = {"dialogue": [
            {"utterance_id": "u1", "speaker": "甲", "text": "停下。", "start": 0, "end": 1},
            {"utterance_id": "u1", "speaker": "甲", "text": "停下。", "start": 0.5, "end": 1.5},
        ]}
        self.check(same)

    def test_timed_draft_voice_occupancy(self):
        doc = {"dialogue": [
            {"id": "a", "speaker": "甲", "start": 0, "end": 1},
            {"id": "b", "speaker": "甲", "start": 0, "end": 1},
        ]}
        self.check(doc, "DIALOGUE_SPEAKER_OVERLAP")
        self.check({"no_dialogue": True,
                    "dialogue": [{"id": "a", "speaker": "甲", "start": 0, "end": 1}]})

    def test_mirror_interval_float_tolerance(self):
        mirror = {
            "dialogue": [{"id": "u", "speaker": "甲", "text": "停", "start": 0, "end": 0.3}],
            "audio_timeline": [{"id": "u", "kind": "dialogue", "speaker": "甲", "text": "停",
                                "start": 0, "end": 0.1 + 0.2}],
        }
        self.check(mirror)
        drifted = {
            "dialogue": [{"id": "u", "speaker": "甲", "text": "停", "start": 0, "end": 0.3}],
            "audio_timeline": [{"id": "u", "kind": "dialogue", "speaker": "甲", "text": "停",
                                "start": 0, "end": 0.301}],
        }
        self.check(drifted, "DIALOGUE_SPEAKER_OVERLAP")
        large_mixed = {
            "dialogue": [{"id": "u", "speaker": "甲", "text": "停", "start": 0,
                          "end": 9007199254740993}],
            "audio_timeline": [{"id": "u", "kind": "dialogue", "speaker": "甲", "text": "停",
                                "start": 0, "end": 9007199254740992.0}],
        }
        for kind in ("sequence", "shot"):
            self.check(large_mixed, "DIALOGUE_SPEAKER_OVERLAP", kind=kind)

    def test_muted_final_dialogue_speaker_contract(self):
        doc = {"edit_complete": True,
               "dialogue": [{"text": "停下。", "start": 0, "end": 1, "muted": True}]}
        self.check(doc, "DIALOGUE_SPEAKER_MISSING")
        ok = {"edit_complete": True, "full_silence": True,
              "dialogue": [{"speaker": "甲", "text": "停下。", "start": 0, "end": 1, "muted": True}]}
        self.check(ok)

    def test_unclassified_audio_flag_types(self):
        for field in ("sound_cues", "audio_events", "audio_timeline"):
            for flag in ("muted", "enabled", "audible"):
                self.check({field: [{flag: 1, "start": 0, "end": 1}]}, "AV_FLAG_TYPE")
        for kind in ("sequence", "shot"):
            self.check({"audio_timeline": {"events": [{"muted": 1, "start": 0, "end": 1}]}},
                       "AV_FLAG_TYPE", kind=kind)
        self.check({"shots": [{"audio_timeline": [{"enabled": 0, "start": 0, "end": 1}]}]},
                   "AV_FLAG_TYPE")

    def test_invalid_optional_event_items(self):
        for field in ("dialogue", "sound_cues", "events", "silence_windows"):
            self.check({"edit_complete": True, field: [123]}, "SEQUENCE_FIELD_TYPE")
        self.check({"beats": ["一拍", {"events": [{"start": 0, "end": 1}]}]})
        self.check({"beats": [123]}, "SEQUENCE_FIELD_TYPE")
