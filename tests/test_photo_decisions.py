"""Synthetic G7 records exercised through the CLI; no visual or release claims."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
CLI = SKILLS / "realistic-photography/scripts/regression_gate.py"
DIMS = "protection overall subject geometry light material imaging color".split()


class PhotoDecisions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "摄影"
        self.folder.mkdir()
        self.record = dict(
            track="generate", baseline_available=True, candidate_visible=True,
            source_bound=False, edit_supported=False, user_feedback="pending",
            target_improved=False, same_root_failures=0,
            comparisons={d: dict(state="same", evidence="fixture") for d in DIMS},
            gates={f"G{i}": "pass" for i in range(7)},
        )

    def invoke(self, record):
        path = self.folder / "复核.json"
        path.write_text(json.dumps(record), encoding="utf-8")
        before = {p: p.read_bytes() for p in self.folder.iterdir()}
        proc = subprocess.run([sys.executable, "-B", str(CLI), str(path)],
                              cwd=self.folder.parent, capture_output=True,
                              text=True, encoding="utf-8")
        self.assertEqual(before, {p: p.read_bytes() for p in self.folder.iterdir()})
        return proc

    def check(self, expected, *, verified=False, technical=False):
        proc = self.invoke(self.record)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], expected, result)
        self.assertIs(result["media_files_verified"], verified)
        self.assertIs(result["technical_candidate_pass"], technical)
        self.assertIs(result["change_path"], self.record["same_root_failures"] >= 2)
        for flag in ("update_baseline", "visual_pass", "independent_generation_pass",
                     "technical_independent_generation_pass"):
            self.assertIs(result[flag], False)

    def test_absolute_gates_before_no_improvement(self):
        for state, expected in (("pass", "keep_baseline"), ("unknown", "hold"), ("fail", "reject")):
            with self.subTest(state=state):
                self.record["gates"]["G3"] = state
                self.check(expected)
        self.record["gates"].update(G3="pass", G6="not_applicable")
        self.check("hold")

    def test_failure_before_uncertainty_but_not_before_edit_binding(self):
        self.record.update(user_feedback="accepted", same_root_failures=2)
        self.record["comparisons"]["material"]["state"] = "unknown"
        self.record["gates"].update(G3="fail", G6="unknown")
        self.check("reject")
        self.record.update(candidate_visible=False)
        self.check("reject")
        self.record.update(track="edit")
        self.check("blocked")

    def test_promoted_baseline_requires_original_even_for_a_tie(self):
        # Existing local color cards are byte fixtures, not photos or real user history.
        media = {}
        for key, name in (("original", "paper"), ("baseline", "moss"),
                          ("candidate", "cloud"), ("edit_source", "ember")):
            data = (SKILLS / f"visual-style-library/assets/{name}.png").read_bytes()
            path = self.folder / f"{key}.png"
            path.write_bytes(data)
            media[key] = dict(id=key, path=path.name, observation="fixture",
                              sha256=hashlib.sha256(data).hexdigest())
        r = self.record
        r.update(case_id="synthetic-product", target_dimension="light",
                 track="edit", source_bound=True, edit_supported=True, media_evidence=media,
                 gate_evidence={key: "fixture" for key in r["gates"]},
                 execution=dict(tool="fixture", kind="generative_edit", postprocessed=False,
                                source_mode="strict_edit", source_id="edit_source",
                                binding_evidence="fixture", output_evidence="fixture"),
                 real_references=[dict(url="https://example.invalid/fixture", viewed=True,
                                       scope="fixture", observation="fixture", limitations="fixture")])
        self.check("hold")
        original = r["original_comparisons"] = deepcopy(r["comparisons"])
        original["color"]["state"] = "unknown"
        self.check("hold")
        original["color"]["state"] = "regressed"
        r["gates"]["G3"] = "unknown"
        self.check("reject")
        original["color"]["state"] = "same"
        r["gates"]["G3"] = "pass"
        self.check("keep_baseline", verified=True)
        baseline_hash = media["baseline"]["sha256"]
        media["baseline"]["sha256"] = "0" * 64
        self.check("hold")
        media["baseline"]["sha256"] = baseline_hash
        media["edit_source"]["path"] = "missing.png"
        self.check("hold")
        media["edit_source"]["path"] = "edit_source.png"
        r["target_improved"] = True
        r["comparisons"]["light"]["state"] = "improved"
        self.check("candidate", verified=True, technical=True)
        media["original"] = dict(media["baseline"])
        original["color"]["state"] = "unknown"
        self.check("hold")
        del r["original_comparisons"]
        self.check("candidate", verified=True, technical=True)

    def test_poster_relight_needs_more_than_fully_transparent_rgb(self):
        from PIL import Image

        def evidence(name, hidden, edge):
            # Synthetic overlay: opaque title stroke, a feathered edge and clear padding.
            im = Image.new("RGBA", (12, 16), hidden)
            im.paste((255, 255, 255, 255), (2, 4, 10, 5))
            im.putpixel((2, 5), edge)
            path = self.folder / f"{name}.png"
            im.save(path)
            return dict(id=name, path=path.name, observation="synthetic title layer",
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest())

        edge = (100, 120, 150, 1)
        clear = (140, 150, 160, 0)
        source = evidence("source", (0, 0, 0, 0), edge)
        other = evidence("other", clear, (100, 120, 150, 250))
        media = dict(original=other, baseline=other, edit_source=source)
        r = self.record
        r.update(case_id="synthetic-poster", track="pixel_adjustment", source_bound=True,
                 user_feedback="accepted",
                 edit_supported=True, target_dimension="light", target_improved=True,
                 media_evidence=media, gate_evidence={k: "fixture" for k in r["gates"]},
                 execution=dict(tool="fixture", kind="pixel_adjustment", postprocessed=True,
                                source_mode="strict_edit", source_id="source",
                                binding_evidence="fixture", output_evidence="fixture"),
                 real_references=[dict(url="https://example.invalid/fixture", viewed=True,
                                       scope="fixture", observation="fixture", limitations="fixture")])
        r["comparisons"]["light"]["state"] = "improved"
        media["candidate"] = evidence("candidate", clear, edge)
        self.assertNotEqual(source["sha256"], media["candidate"]["sha256"])
        self.check("hold")
        r["user_feedback"] = "pending"
        # Keep alpha-only changes and RGB at even the faintest nonzero alpha.
        for changed in ((100, 120, 150, 2), (101, 120, 150, 1)):
            media["candidate"] = evidence("candidate", clear, changed)
            self.check("candidate", verified=True, technical=True)
        media["edit_source"] = dict(source, sha256="0" * 64)
        self.check("hold")

    def test_malformed_reviews_are_input_errors_not_verdicts(self):
        for field, value in (("comparisons", None), ("comparisons", DIMS),
                             ("gates", None), ("gates", dict(self.record["gates"], G3=[]))):
            with self.subTest(field=field, value=value):
                proc = self.invoke(dict(self.record, **{field: value}))
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertEqual(proc.stdout, "")
                self.assertIn(field, proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
