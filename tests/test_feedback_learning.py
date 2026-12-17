"""Regression suite for the Framecraft local feedback and learning mechanism.

Kept strictly separate from frozen visual/prompt benchmarks. Covers the full
security, state-machine, consent, privacy, portability, and read-only review
checklist (P0/P1/P2) for ``skills/framecraft/scripts/feedback.py``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "framecraft" / "scripts" / "feedback.py"


class FeedbackLearningTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="framecraft-fb-test-")
        self.tmp_root = Path(self._tmp.name)
        self.store = self.tmp_root / "memory"

    def tearDown(self):
        self._tmp.cleanup()

    def invoke(
        self,
        *args: str,
        stdin_obj: dict | None = None,
        stdin_text: str | None = None,
        store: Path | None = None,
        as_of: str = "2026-12-17",
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess:
        cmd = [
            sys.executable,
            str(SCRIPT),
            "--store",
            str(store or self.store),
            "--as-of",
            as_of,
            *args,
        ]
        if stdin_obj is not None:
            stdin_text = json.dumps(stdin_obj, ensure_ascii=False)
        return subprocess.run(
            cmd,
            input=stdin_text,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
            env=env,
        )

    def run_cli(
        self,
        *args: str,
        stdin_obj: dict | None = None,
        stdin_text: str | None = None,
        store: Path | None = None,
        as_of: str = "2026-12-17",
        expect: int = 0,
        env: dict[str, str] | None = None,
    ) -> dict:
        proc = self.invoke(
            *args,
            stdin_obj=stdin_obj,
            stdin_text=stdin_text,
            store=store,
            as_of=as_of,
            env=env,
        )
        self.assertEqual(
            proc.returncode,
            expect,
            f"args={args}\nstdout={proc.stdout}\nstderr={proc.stderr}",
        )
        raw = proc.stdout if expect == 0 else proc.stderr
        return json.loads(raw)

    @staticmethod
    def snapshot_tree(root: Path) -> dict[str, tuple[str, bytes | None, int]]:
        snap: dict[str, tuple[str, bytes | None, int]] = {}
        if not root.exists():
            return snap
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(root).as_posix()
            st = path.stat()
            if path.is_dir():
                snap[rel] = ("dir", None, st.st_mtime_ns)
            elif path.is_file():
                snap[rel] = ("file", path.read_bytes(), st.st_mtime_ns)
        return snap

    def make_dir_link(self, link: Path, target: Path) -> str:
        link.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.symlink(target, link, target_is_directory=True)
            return "symlink"
        except OSError:
            pass
        if os.name == "nt":
            proc = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                return "junction"
            reason = (proc.stderr or proc.stdout).strip()
        else:
            reason = "symlink not permitted"
        self.skipTest(f"Cannot create directory symlink/junction on this platform: {reason}")

    def test_help_and_self_test(self):
        help_proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=True,
        )
        for token in ("recall", "forget", "distill", "init"):
            self.assertIn(token, help_proc.stdout)

        st_proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--self-test"],
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=True,
        )
        self.assertIn("OK", st_proc.stdout)

    # P0: ordinary repo (.git dir), worktree (.git file), uncreated subdir all refused.
    def test_p0_refuses_store_inside_git_repo_worktree_and_uncreated_subdir(self):
        repo = self.tmp_root / "ordinary_repo"
        (repo / ".git").mkdir(parents=True)
        repo_store = repo / "uncreated" / "nested" / "memory"
        err = self.run_cli("init", "--mode", "personal", store=repo_store, expect=2)
        self.assertFalse(err["ok"])
        self.assertIn("Refusing", err["error"])
        self.assertFalse(repo_store.exists())

        worktree = self.tmp_root / "linked_worktree"
        worktree.mkdir()
        (worktree / ".git").write_text("gitdir: ../ordinary_repo/.git/worktrees/wt\n", encoding="utf-8")
        wt_store = worktree / "not_created_yet" / "memory"
        err2 = self.run_cli("status", store=wt_store, expect=2)
        self.assertFalse(err2["ok"])
        self.assertIn("Refusing", err2["error"])
        self.assertFalse(wt_store.exists())

        skill_store = ROOT / "skills" / "framecraft" / "local-mem-should-not-exist"
        err3 = self.run_cli("init", "--mode", "personal", store=skill_store, expect=2)
        self.assertFalse(err3["ok"])
        self.assertFalse(skill_store.exists())

    # P0: directory junction / symlink inside store must never touch external files.
    def test_p0_store_boundary_rejects_directory_junction_or_symlink(self):
        self.run_cli("init", "--mode", "personal")
        external = self.tmp_root / "external_project"
        external.mkdir()
        victim = external / "feedback.jsonl"
        victim_text = (
            json.dumps(
                {
                    "v": 1,
                    "seq": 1,
                    "id": "victim_001",
                    "kind": "project_fact",
                    "scope": {"project": "p1"},
                    "observation": "VICTIM_EXTERNAL_CONTENT",
                    "status": "confirmed",
                },
                ensure_ascii=False,
            )
            + "\n"
        )
        victim.write_text(victim_text, encoding="utf-8")

        link = self.store / "projects" / "p1"
        kind = self.make_dir_link(link, external)
        try:
            payload = {
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "attempt to write through link",
            }
            rec_err = self.run_cli("record", "--stdin", stdin_obj=payload, expect=2)
            self.assertFalse(rec_err["ok"])
            self.assertIn("symlink", rec_err["error"].lower())
            self.assertEqual(victim.read_text(encoding="utf-8"), victim_text)

            read_err = self.run_cli("recall", "--project", "p1", expect=2)
            self.assertFalse(read_err["ok"])
            self.assertEqual(victim.read_text(encoding="utf-8"), victim_text)

            forget_proj_err = self.run_cli("forget", "--project", "p1", expect=2)
            self.assertFalse(forget_proj_err["ok"])
            self.assertTrue(victim.is_file())
            self.assertEqual(victim.read_text(encoding="utf-8"), victim_text)

            forget_all_err = self.run_cli("forget", "--all", expect=2)
            self.assertFalse(forget_all_err["ok"])
            self.assertTrue(victim.is_file())
            self.assertEqual(victim.read_text(encoding="utf-8"), victim_text)
            self.assertIn(kind, ("symlink", "junction"))
        finally:
            try:
                if link.is_symlink():
                    link.unlink()
                elif os.path.lexists(link):
                    os.rmdir(link)
            except OSError:
                pass

    # P0: file symlink inside store rejected (skip with explicit reason if OS denies creation).
    def test_p0_store_boundary_rejects_file_symlink(self):
        self.run_cli("init", "--mode", "personal")
        profile_dir = self.store / "profiles" / "default"
        profile_dir.mkdir(parents=True)
        victim = self.tmp_root / "victim_observations.txt"
        victim_text = "VICTIM_FILE_CONTENT_MUST_SURVIVE\n"
        victim.write_text(victim_text, encoding="utf-8")
        link = profile_dir / "observations.jsonl"
        try:
            os.symlink(victim, link)
        except OSError as exc:
            self.skipTest(
                "File symlink requires elevated/developer-mode privilege on this platform; "
                f"directory junction test covers the boundary check ({exc})"
            )
        try:
            err = self.run_cli(
                "record",
                "--stdin",
                stdin_obj={"kind": "observation", "observation": "through file link"},
                expect=2,
            )
            self.assertFalse(err["ok"])
            self.assertEqual(victim.read_text(encoding="utf-8"), victim_text)

            forget_err = self.run_cli("forget", "--all", expect=2)
            self.assertFalse(forget_err["ok"])
            self.assertTrue(victim.is_file())
            self.assertEqual(victim.read_text(encoding="utf-8"), victim_text)
        finally:
            try:
                link.unlink()
            except OSError:
                pass

    # P0: unrelated user files preserved; uninitialized dir refuses forget.
    def test_p0_forget_preserves_user_files_and_requires_initialized_store(self):
        uninit = self.tmp_root / "uninitialized"
        uninit.mkdir()
        user_note = uninit / "user_notes.txt"
        user_note.write_text("keep me untouched\n", encoding="utf-8")
        for args in (("forget", "--all"), ("forget", "--project", "p1")):
            err = self.run_cli(*args, store=uninit, expect=2)
            self.assertFalse(err["ok"])
            self.assertIn("uninitialized", err["error"].lower())
            self.assertEqual(user_note.read_text(encoding="utf-8"), "keep me untouched\n")
            self.assertFalse((uninit / "settings.json").exists())

        self.run_cli("init", "--mode", "personal")
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "p1 rejection",
            },
        )
        p1_user_file = self.store / "projects" / "p1" / "user_notes.txt"
        p1_user_file.write_text("project one user notes\n", encoding="utf-8")
        self.run_cli("forget", "--project", "p1")
        self.assertTrue(p1_user_file.is_file())
        self.assertEqual(p1_user_file.read_text(encoding="utf-8"), "project one user notes\n")
        self.assertFalse((self.store / "projects" / "p1" / "feedback.jsonl").exists())
        self.assertFalse((self.store / "projects" / "p1" / "state.md").exists())

        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p2", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "p2 rejection",
            },
        )
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "keep natural skin texture",
                "user_confirmed": True,
            },
        )
        p2_user_file = self.store / "projects" / "p2" / "user_notes.txt"
        p2_user_file.write_text("project two user notes\n", encoding="utf-8")
        profile_user_file = self.store / "profiles" / "default" / "user_profile.txt"
        profile_user_file.write_text("profile user notes\n", encoding="utf-8")

        res = self.run_cli("forget", "--all")
        self.assertTrue(res["ok"])
        self.assertTrue(res["settings_preserved"])
        self.assertTrue(p1_user_file.is_file())
        self.assertTrue(p2_user_file.is_file())
        self.assertEqual(p2_user_file.read_text(encoding="utf-8"), "project two user notes\n")
        self.assertTrue(profile_user_file.is_file())
        settings = json.loads((self.store / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["mode"], "personal")
        status = self.run_cli("status")
        self.assertTrue(status["initialized"])
        self.assertEqual(status["mode"], "personal")

    # P0: multiple delete selectors rejected by argparse (exit 2).
    def test_p0_multiple_delete_selectors_rejected_at_parse_time(self):
        combos = [
            ("forget", "--project", "p1", "--id", "fb_001"),
            ("forget", "--project", "p1", "--all"),
            ("forget", "--id", "fb_001", "--dimension", "skin"),
            ("forget", "--project", "p1", "--dimension", "skin", "--all"),
            ("undo", "--last", "--id", "fb_001"),
        ]
        for combo in combos:
            store = self.tmp_root / "parse_store"
            proc = self.invoke(*combo, store=store)
            self.assertEqual(proc.returncode, 2, f"combo={combo}\nstderr={proc.stderr}")
            self.assertTrue(proc.stderr.strip())
            self.assertFalse(store.exists())

    # P1: undo evidence then a single forget --project erases all derived private text.
    def test_p1_undo_evidence_then_single_forget_project_erases_all_text(self):
        self.run_cli("init", "--mode", "personal")
        evidence_marker = "UNIQUE_EVIDENCE_TOKEN_ALPHA_91"
        rule_marker = "UNIQUE_DERIVED_RULE_TOKEN_BETA_72"
        ev = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "scope": {"project": "p_secret", "shot": "S01", "medium": "ink_wash"},
                "dimension": "whitespace",
                "observation": f"留白准确 {evidence_marker}",
            },
        )["record"]
        pref = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "whitespace",
                "applies_to": {"medium": "ink_wash"},
                "rule": f"保留留白 {rule_marker}",
                "evidence_ids": [ev["id"]],
                "user_confirmed": True,
            },
        )["record"]

        undone = self.run_cli("undo", "--id", ev["id"])
        self.assertIn(pref["id"], undone["invalidated_derived"])

        # Deliberately only ONE forget command (no extra forget --id).
        deleted = self.run_cli("forget", "--project", "p_secret")
        self.assertIn(ev["id"], deleted["deleted_ids"])
        self.assertIn(pref["id"], deleted["deleted_ids"])

        for file_path in self.store.rglob("*"):
            if file_path.is_file():
                content = file_path.read_text(encoding="utf-8")
                self.assertNotIn(evidence_marker, content, str(file_path))
                self.assertNotIn(rule_marker, content, str(file_path))

    # P1: duplicate custom IDs across projects rejected; deleted highest ID not reused.
    def test_p1_duplicate_custom_id_across_projects_and_no_id_reuse(self):
        self.run_cli("init", "--mode", "personal")
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "id": "shared_custom_001",
                "scope": {"project": "p1"},
                "observation": "fact in p1",
            },
        )
        dup = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "id": "shared_custom_001",
                "scope": {"project": "p2"},
                "observation": "fact in p2",
            },
            expect=2,
        )
        self.assertIn("Duplicate", dup["error"])
        self.assertFalse((self.store / "projects" / "p2").exists())

        ids = []
        for i in range(3):
            rec = self.run_cli(
                "record",
                "--stdin",
                stdin_obj={"kind": "observation", "observation": f"note {i}"},
            )["record"]
            ids.append(rec["id"])
        self.assertEqual(ids, ["fb_001", "fb_002", "fb_003"])

        self.run_cli("forget", "--id", "fb_003")
        new_rec = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "after delete"},
        )["record"]
        self.assertEqual(new_rec["id"], "fb_004")
        self.assertNotIn(new_rec["id"], ids)

    # P1: same-day mixed events across files undo strictly reverse by global seq.
    def test_p1_mixed_events_same_day_undo_last_reverse_global_seq(self):
        self.run_cli("init", "--mode", "personal")
        payloads = [
            {
                "kind": "project_fact",
                "scope": {"project": "p_mix", "shot": "S01"},
                "observation": "mixed fact",
            },
            {
                "kind": "trial",
                "scope": {"project": "p_mix", "shot": "S01"},
                "dimension": "hands_anatomy",
                "baseline_o": "O1",
                "candidate_c": "C1",
                "variable_changed": "grip",
                "outcome": "no_change",
            },
            {
                "kind": "rejection",
                "scope": {"project": "p_mix", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "mixed rejection",
            },
            {
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "mixed preference rule",
                "user_confirmed": True,
            },
            {
                "kind": "provider_note",
                "model": "model_mix",
                "channel": "api",
                "observation": "mixed provider note",
            },
        ]
        ids: list[str] = []
        seqs: list[int] = []
        for payload in payloads:
            rec = self.run_cli("record", "--stdin", stdin_obj=payload)["record"]
            ids.append(rec["id"])
            seqs.append(rec["seq"])
        self.assertEqual(seqs, sorted(seqs))
        self.assertEqual(len(set(seqs)), len(seqs))

        for expected_id in reversed(ids):
            res = self.run_cli("undo", "--last")
            self.assertEqual(res["id"], expected_id)
            self.assertEqual(res["status"], "revoked")
        err = self.run_cli("undo", "--last", expect=2)
        self.assertIn("No active record", err["error"])

    # P1: consent downgrade personal -> project --project p1 -> session_only.
    def test_p1_consent_downgrade_personal_project_p1_session_only(self):
        self.run_cli("init", "--mode", "personal")
        confirmed = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "lighting_dark_side",
                "polarity": "positive",
                "applies_to": {"medium": "photoreal"},
                "rule": "allow shadow side",
                "user_confirmed": True,
            },
        )["record"]
        candidate = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "candidate skin rule",
            },
        )["record"]
        self.assertEqual(candidate["status"], "candidate")

        downgraded = self.run_cli("init", "--mode", "project", "--project", "p1")
        self.assertEqual(downgraded["settings"]["mode"], "project")
        self.assertIn("p1", downgraded["settings"]["authorized_projects"])

        # Recording opposite evidence in p1 must not pause personal preference or return cross-project evidence.
        res = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal"},
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "p1 opposite local feedback",
            },
        )
        self.assertTrue(res["ok"])
        self.assertNotIn("paused_conflicting_preferences", res)
        self.assertNotIn("threshold", res)

        status = self.run_cli("status", "--include-personal")
        self.assertEqual(status["counts"]["confirmed_preferences"], 1)
        self.assertEqual(status["counts"]["candidate_preferences"], 1)
        self.assertEqual(status["counts"]["paused_preferences"], 0)
        self.assertEqual(status["confirmed_preferences"][0]["id"], confirmed["id"])

        recalled = self.run_cli("recall", "--medium", "photoreal")
        self.assertEqual(recalled["mode"], "project")
        self.assertEqual(recalled["soft_preferences"], [])
        self.assertEqual(recalled["provider_reminders"], [])

        # Unauthorized project p2 is forbidden.
        p2_err = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p2", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "unauthorized p2",
            },
            expect=2,
        )
        self.assertIn("authorized_projects", p2_err["error"])

        # Personal preference mutations forbidden in project mode.
        for action, target in (
            ("confirm", candidate["id"]),
            ("pause", confirmed["id"]),
            ("resume", confirmed["id"]),
        ):
            err = self.run_cli(action, "--id", target, expect=2)
            self.assertIn("personal", err["error"])
        status_after = self.run_cli("status", "--include-personal")
        self.assertEqual(status_after["counts"]["confirmed_preferences"], 1)
        self.assertEqual(status_after["counts"]["candidate_preferences"], 1)

        # Downgrade further to session_only blocks persistence and recall.
        sess = self.run_cli("init", "--mode", "session_only")
        self.assertEqual(sess["settings"]["mode"], "session_only")
        blocked = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "blocked in session only",
            },
            expect=2,
        )
        self.assertIn("session_only", blocked["error"])
        recalled_sess = self.run_cli("recall", "--medium", "photoreal")
        self.assertEqual(recalled_sess["soft_preferences"], [])
        self.assertEqual(recalled_sess["provider_reminders"], [])

    # P1: conflict pause uses exact condition matching and undo restores prior status.
    def test_p1_conflict_pause_exact_matching_and_undo_restores(self):
        self.run_cli("init", "--mode", "personal")
        pref = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "lighting_dark_side",
                "polarity": "positive",
                "applies_to": {"medium": "photoreal", "use": "portrait"},
                "excludes": ["id_photo"],
                "rule": "Allow dark side to carry mood.",
                "user_confirmed": True,
            },
        )["record"]

        non_conflicts = [
            {
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal", "use": "poster"},
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "different use",
            },
            {
                "kind": "rejection",
                "scope": {
                    "project": "p1",
                    "shot": "S02",
                    "medium": "photoreal",
                    "use": "portrait",
                    "context_tags": ["id_photo"],
                },
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "excluded context",
            },
            {
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S03", "medium": "photoreal"},
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "missing use condition",
            },
            {
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S04", "medium": "photoreal", "use": "portrait"},
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "expired opposite evidence",
                "at": "2026-01-01",
                "expires": "2026-02-01",
            },
        ]
        for payload in non_conflicts:
            res = self.run_cli("record", "--stdin", stdin_obj=payload)
            self.assertNotIn(pref["id"], res.get("paused_conflicting_preferences", []))

        status = self.run_cli("status", "--include-personal")
        self.assertEqual(status["counts"]["confirmed_preferences"], 1)
        self.assertEqual(status["counts"]["paused_preferences"], 0)
        hit = self.run_cli("recall", "--medium", "photoreal", "--use", "portrait")
        self.assertEqual([r["id"] for r in hit["soft_preferences"]], [pref["id"]])

        opp = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S05", "medium": "photoreal", "use": "portrait"},
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "阴影太暗压死表情",
            },
        )
        self.assertIn(pref["id"], opp.get("paused_conflicting_preferences", []))
        paused_status = self.run_cli("status", "--include-personal")
        self.assertEqual(paused_status["counts"]["confirmed_preferences"], 0)
        self.assertEqual(paused_status["counts"]["paused_preferences"], 1)
        self.assertEqual(
            self.run_cli("recall", "--medium", "photoreal", "--use", "portrait")["soft_preferences"],
            [],
        )

        undone = self.run_cli("undo", "--id", opp["record"]["id"])
        self.assertIn(pref["id"], undone["restored_preferences"])
        restored_status = self.run_cli("status", "--include-personal")
        self.assertEqual(restored_status["counts"]["confirmed_preferences"], 1)
        self.assertEqual(restored_status["counts"]["paused_preferences"], 0)
        restored_hit = self.run_cli("recall", "--medium", "photoreal", "--use", "portrait")
        self.assertEqual([r["id"] for r in restored_hit["soft_preferences"]], [pref["id"]])

    # P1: conservative learning thresholds (no work identity, missing medium, polarity separation).
    def test_p1_learning_threshold_conservative_counting(self):
        self.run_cli("init", "--mode", "personal")

        # Same candidate without work_id/project/shot stays one work even if reported twice.
        for i in range(2):
            res = self.run_cli(
                "record",
                "--stdin",
                stdin_obj={
                    "kind": "rejection",
                    "scope": {"medium": "photoreal"},
                    "candidate": "same_candidate",
                    "dimension": "hands_anatomy",
                    "observation": f"same candidate report {i}",
                },
            )
            self.assertEqual(res["threshold"]["distinct_works"], 1)
            self.assertEqual(res["threshold"]["threshold_stage"], "single_case")

        r1 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "medium": "2d_anime"},
                "dimension": "costume_plainness",
                "observation": "missing medium baseline one",
            },
        )
        self.assertEqual(r1["threshold"]["distinct_works"], 1)
        r2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S02"},
                "dimension": "costume_plainness",
                "observation": "missing medium two",
            },
        )
        self.assertEqual(r2["threshold"]["distinct_works"], 1)
        self.assertEqual(r2["threshold"]["threshold_stage"], "single_case")
        r3 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S03"},
                "dimension": "costume_plainness",
                "observation": "missing medium three",
            },
        )
        self.assertEqual(r3["threshold"]["distinct_works"], 2)
        self.assertEqual(r3["threshold"]["threshold_stage"], "candidate_hypothesis")
        self.assertNotIn(r1["record"]["id"], r3["threshold"]["evidence_ids"])

        # Different polarity never aggregates into the same evidence count.
        rn1 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "W01", "medium": "ink_wash"},
                "dimension": "whitespace_balance",
                "polarity": "negative",
                "observation": "negative one",
            },
        )
        rn2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "W02", "medium": "ink_wash"},
                "dimension": "whitespace_balance",
                "polarity": "negative",
                "observation": "negative two",
            },
        )
        self.assertEqual(rn1["threshold"]["distinct_works"], 1)
        self.assertEqual(rn2["threshold"]["distinct_works"], 2)
        rp1 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "W03", "medium": "ink_wash"},
                "dimension": "whitespace_balance",
                "polarity": "positive",
                "observation": "positive one",
            },
        )
        self.assertEqual(rp1["threshold"]["distinct_works"], 1)
        self.assertEqual(rp1["threshold"]["threshold_stage"], "single_case")
        self.assertNotIn(rn1["record"]["id"], rp1["threshold"]["evidence_ids"])
        rp2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "W04", "medium": "ink_wash"},
                "dimension": "whitespace_balance",
                "polarity": "positive",
                "observation": "positive two",
            },
        )
        self.assertEqual(rp2["threshold"]["distinct_works"], 2)
        self.assertEqual(rp2["threshold"]["threshold_stage"], "candidate_hypothesis")

    # P1: O/B/C state machine and two-round stop-loss guards.
    def test_p1_obc_state_machine_and_stop_loss_guards(self):
        self.run_cli("init", "--mode", "personal")

        def record_trial(shot: str, dimension: str, **fields):
            payload = {
                "kind": "trial",
                "scope": {"project": "p_obc", "shot": shot},
                "dimension": dimension,
                "baseline_o": "O_v1",
                "candidate_c": "C_01",
                "variable_changed": "v0",
                "outcome": "no_change",
            }
            payload.update(fields)
            return self.run_cli("record", "--stdin", stdin_obj=payload)["stop_loss"]

        first = record_trial("S_MAIN", "face_naturalness", best_b="B_v1", candidate_c="C_01", variable_changed="v0")
        self.assertEqual(first["consecutive_failures"], 1)
        self.assertEqual(first["best_b"], "B_v1")

        accepted = record_trial(
            "S_MAIN",
            "face_naturalness",
            outcome="accepted",
            candidate_c="C_02",
            variable_changed="v1",
        )
        self.assertEqual(accepted["best_b"], "C_02")
        self.assertEqual(accepted["baseline_o"], "O_v1")
        self.assertEqual(accepted["latest_c"], "C_02")
        self.assertEqual(accepted["consecutive_failures"], 0)

        # improved carrying an old best_b must reset streak but never downgrade B or mutate O.
        improved = record_trial(
            "S_MAIN",
            "face_naturalness",
            outcome="improved",
            baseline_o="O_HACK",
            best_b="B_v1",
            candidate_c="C_03",
            variable_changed="v2",
        )
        self.assertEqual(improved["baseline_o"], "O_v1")
        self.assertEqual(improved["best_b"], "C_02")
        self.assertEqual(improved["latest_c"], "C_03")
        self.assertEqual(improved["consecutive_failures"], 0)
        self.assertFalse(improved["stop_loss_triggered"])

        # Guards: non-comparable, missing variable, no media, and same-variable resampling.
        g1 = record_trial(
            "S_GUARD",
            "hands_anatomy",
            candidate_c="G1",
            variable_changed="angle",
            comparable=False,
        )
        self.assertEqual(g1["consecutive_failures"], 0)
        g2 = record_trial(
            "S_GUARD",
            "hands_anatomy",
            candidate_c="G2",
            variable_changed="",
        )
        self.assertEqual(g2["consecutive_failures"], 0)
        g3 = record_trial(
            "S_GUARD",
            "hands_anatomy",
            source="user_explained",
            candidate_c="G3",
            variable_changed="grip",
        )
        self.assertEqual(g3["consecutive_failures"], 0)
        g4 = record_trial(
            "S_GUARD",
            "hands_anatomy",
            candidate_c="G4",
            variable_changed="angle",
            outcome="no_change",
        )
        self.assertEqual(g4["consecutive_failures"], 1)
        self.assertFalse(g4["stop_loss_triggered"])
        g5 = record_trial(
            "S_GUARD",
            "hands_anatomy",
            candidate_c="G5",
            variable_changed="angle",
            outcome="regressed",
        )
        self.assertEqual(g5["consecutive_failures"], 1)
        self.assertFalse(g5["stop_loss_triggered"])
        g6 = record_trial(
            "S_GUARD",
            "hands_anatomy",
            candidate_c="G6",
            variable_changed="lighting",
            outcome="regressed",
        )
        self.assertEqual(g6["consecutive_failures"], 2)
        self.assertTrue(g6["stop_loss_triggered"])
        self.assertEqual(g6["failed_variables"], ["angle", "lighting"])
        self.assertEqual(g6["latest_c"], "G6")

        state_md = (self.store / "projects" / "p_obc" / "state.md").read_text(encoding="utf-8")
        self.assertIn("O=O_v1", state_md)
        self.assertIn("B=C_02", state_md)
        self.assertIn("C=C_03", state_md)
        self.assertIn("C=G6", state_md)
        self.assertIn("已触发两轮止损", state_md)

    # P1: preference state machine strictness and non-extending resume.
    def test_p1_preference_state_machine_strict_bool_confirm_resume_expiry(self):
        self.run_cli("init", "--mode", "personal")
        base_pref = {
            "kind": "preference",
            "dimension": "skin",
            "applies_to": {"medium": "photoreal"},
            "rule": "keep pores",
        }

        str_bool = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={**base_pref, "user_confirmed": "false"},
            expect=2,
        )
        self.assertIn("JSON boolean", str_bool["error"])

        forced_confirmed = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={**base_pref, "status": "confirmed", "user_confirmed": False},
            expect=2,
        )
        self.assertIn("user_confirmed", forced_confirmed["error"])

        obs = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "not a preference"},
        )["record"]
        non_pref = self.run_cli("confirm", "--id", obs["id"], expect=2)
        self.assertIn("not a preference", non_pref["error"])

        candidate = self.run_cli("record", "--stdin", stdin_obj=base_pref)["record"]
        self.assertEqual(candidate["status"], "candidate")
        confirmed = self.run_cli("confirm", "--id", candidate["id"], as_of="2026-12-17")
        self.assertEqual(confirmed["status"], "confirmed")
        confirmed_expiry = confirmed["expires"]
        self.assertIsNotNone(confirmed_expiry)
        paused = self.run_cli("pause", "--id", candidate["id"], as_of="2027-01-10")
        self.assertEqual(paused["status"], "paused")
        self.assertEqual(paused["expires"], confirmed_expiry)
        resumed = self.run_cli("resume", "--id", candidate["id"], as_of="2027-02-10")
        self.assertEqual(resumed["status"], "confirmed")
        self.assertEqual(resumed["expires"], confirmed_expiry)

        # Resume rejects unconfirmed candidates.
        candidate2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={**base_pref, "rule": "candidate two"},
        )["record"]
        cand_resume = self.run_cli("resume", "--id", candidate2["id"], expect=2)
        self.assertIn("Cannot resume", cand_resume["error"])

        # Resume rejects revoked preferences.
        self.run_cli("confirm", "--id", candidate2["id"])
        self.run_cli("undo", "--id", candidate2["id"])
        revoked_resume = self.run_cli("resume", "--id", candidate2["id"], expect=2)
        self.assertIn("Cannot resume", revoked_resume["error"])

    # P1: secret blocking and sanitized distill taxonomy with zero private leakage.
    def test_p1_secrets_blocked_and_distill_maps_free_text_to_other(self):
        self.run_cli("init", "--mode", "personal")
        secret_payloads = [
            "request header X-API-Key: abcd1234efgh",
            "Authorization: Basic dXNlcjpwYXNz",
            "Bearer abcd",
            "https://example.test/image.png?sig=abc123",
            "https://example.test/image.png?token=xy",
        ]
        for text in secret_payloads:
            err = self.run_cli(
                "record",
                "--stdin",
                stdin_obj={"kind": "observation", "observation": text},
                expect=2,
            )
            self.assertFalse(err["ok"])
            self.assertIn("Blocked sensitive payload", err["error"])

        dim_marker = "PRIVDIM_MARKER_7Q"
        med_marker = "PRIVMED_MARKER_9Z"
        obs_marker = "PRIVOBS_MARKER_3K"
        for project, shot in (("p1", "S01"), ("p1", "S02"), ("p2", "S01")):
            self.run_cli(
                "record",
                "--stdin",
                stdin_obj={
                    "kind": "rejection",
                    "scope": {"project": project, "shot": shot, "medium": med_marker},
                    "dimension": dim_marker,
                    "observation": f"free text {obs_marker}",
                },
            )
        distilled = self.run_cli("distill", "--dry-run")
        self.assertFalse(distilled["modified_skill_files"])
        self.assertTrue(distilled["dry_run"])
        output_text = json.dumps(distilled, ensure_ascii=False)
        for marker in (dim_marker, med_marker, obs_marker):
            self.assertNotIn(marker, output_text)
        candidates = distilled["sanitized_promotion_candidates"]
        self.assertTrue(
            any(
                c["dimension"] == "other" and c["medium"] == "other" and c["distinct_works"] == 3
                for c in candidates
            ),
            candidates,
        )

    # P1: invalid expires rejected without ledger damage; U+2028 text readable/writable.
    def test_p1_invalid_expires_and_unicode_line_separator(self):
        self.run_cli("init", "--mode", "personal")
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "baseline valid"},
        )
        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        settings_file = self.store / "settings.json"
        obs_before = obs_path.read_bytes()
        settings_before = settings_file.read_bytes()

        err1 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "bad expires",
                "user_confirmed": True,
                "expires": "2026-13-40",
            },
            expect=2,
        )
        self.assertIn("Invalid", err1["error"])
        self.assertEqual(obs_path.read_bytes(), obs_before)
        self.assertEqual(settings_file.read_bytes(), settings_before)

        err2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "observation",
                "observation": "bad calendar date",
                "expires": "2026-02-30",
            },
            expect=2,
        )
        self.assertIn("Invalid calendar date", err2["error"])
        self.assertEqual(obs_path.read_bytes(), obs_before)
        self.assertEqual(settings_file.read_bytes(), settings_before)

        # CLI input with U+2028 is sanitized to a single line and readable.
        with_sep = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "第一行\u2028第二行"},
        )["record"]
        self.assertIn("第一行", with_sep["observation"])
        self.assertIn("第二行", with_sep["observation"])
        self.assertNotIn("\u2028", with_sep["observation"])

        # Raw literal U+2028 inside a JSONL string must parse on read and be escaped on rewrite.
        raw_lines = obs_path.read_text(encoding="utf-8").split("\n")
        parsed_records = [json.loads(line) for line in raw_lines if line.strip()]
        target = next(r for r in parsed_records if r["id"] == with_sep["id"])
        target["observation"] = "原样\u2028分隔"
        literal_lines = [json.dumps(r, ensure_ascii=False, sort_keys=True) for r in parsed_records]
        self.assertIn("\u2028", "\n".join(literal_lines))
        obs_path.write_text("\n".join(literal_lines) + "\n", encoding="utf-8", newline="\n")

        self.run_cli("status")
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "trigger rewrite"},
        )
        rewritten = obs_path.read_text(encoding="utf-8")
        self.assertNotIn("\u2028", rewritten)
        self.assertIn("\\u2028", rewritten)
        self.run_cli("status")

    # P1: Windows-unsafe project IDs rejected; cp1252 pipe handles Chinese losslessly.
    def test_p1_windows_project_ids_and_cp1252_pipe(self):
        for bad in ("Alpha", "p1.", "CON", "p1\n"):
            err = self.run_cli("init", "--mode", "project", "--project", bad, expect=2)
            self.assertFalse(err["ok"])
            self.assertIn("Invalid project", err["error"])
        good = self.run_cli("init", "--mode", "project", "--project", "p_1-ok")
        self.assertEqual(good["settings"]["authorized_projects"], ["p_1-ok"])

        self.run_cli("init", "--mode", "personal")
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "cp1252"
        env.pop("PYTHONUTF8", None)
        chinese_text = "中文测试：水面倒影略显僵硬，保留自然肤质"
        rec = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": chinese_text},
            env=env,
        )["record"]
        self.assertEqual(rec["observation"], chinese_text)
        pref_text = "保留自然肤质与光影层次"
        pref = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": pref_text,
                "user_confirmed": True,
            },
            env=env,
        )["record"]
        self.assertEqual(pref["rule"], pref_text)
        recalled = self.run_cli("recall", "--medium", "photoreal", env=env)
        self.assertEqual(recalled["soft_preferences"][0]["rule"], pref_text)

        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        raw = obs_path.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r\n", raw)
        self.assertIn(chinese_text.encode("utf-8"), raw)

    # P2: recall/distill truly read-only; soft cap rules; markdown safety; directory cleanup.
    def test_p2_readonly_recall_distill_soft_cap_markdown_and_cleanup(self):
        self.run_cli("init", "--mode", "personal")
        pref_ids: list[str] = []
        for i in range(3):
            rec = self.run_cli(
                "record",
                "--stdin",
                stdin_obj={
                    "kind": "preference",
                    "dimension": f"dim_{i}",
                    "polarity": "positive",
                    "applies_to": {"medium": "photoreal", "use": "portrait"},
                    "rule": f"portrait rule {i}",
                    "user_confirmed": True,
                },
            )["record"]
            pref_ids.append(rec["id"])
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "provider_note",
                "model": "gpt-image-2.6-sunburst",
                "channel": "api",
                "medium": "photoreal",
                "dimension": "ref_pose_leak",
                "observation": "Reference pose occasionally leaked.",
                "check_hint": "Verify pose independence.",
            },
        )
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "scope": {
                    "project": "p_md",
                    "shot": "S01\n## INJECTED_HEADING",
                    "asset": "CHAR_A",
                },
                "observation": "fact body text",
            },
        )
        state_md = (self.store / "projects" / "p_md" / "state.md").read_text(encoding="utf-8")
        self.assertIn("fact body text", state_md)
        for line in state_md.splitlines():
            if line.startswith("## "):
                self.assertIn(
                    line,
                    {"## 已确认项目事实", "## O/B/C 与两轮止损状态", "## 有效局部反馈"},
                )
        self.assertNotIn("\n## INJECTED_HEADING", state_md)

        before = self.snapshot_tree(self.store)

        recall_hit = self.run_cli(
            "recall",
            "--medium",
            "photoreal",
            "--use",
            "portrait",
            "--model",
            "gpt-image-2.6-sunburst",
            "--channel",
            "api",
        )
        self.assertEqual(len(recall_hit["soft_preferences"]), 2)
        self.assertEqual(len(recall_hit["provider_reminders"]), 1)
        bad_cap = self.run_cli(
            "recall",
            "--medium",
            "photoreal",
            "--use",
            "portrait",
            "--max-soft",
            "8",
            expect=2,
        )
        self.assertIn("between 0 and 3", bad_cap["error"])
        distilled = self.run_cli("distill", "--dry-run")
        self.assertTrue(distilled["ok"])

        after = self.snapshot_tree(self.store)
        self.assertEqual(before, after)

        for pid in pref_ids:
            self.run_cli("forget", "--id", pid)
        self.assertFalse((self.store / "profiles").exists())


if __name__ == "__main__":
    unittest.main()
