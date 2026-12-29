"""Regression suite for the Framecraft local feedback and learning mechanism.

Kept strictly separate from frozen visual/prompt benchmarks. Covers the full
security, state-machine, consent, privacy, portability, and read-only review
checklist (P0/P1/P2) for ``skills/framecraft/scripts/feedback.py``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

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

    @unittest.skipIf(os.name == "nt", "POSIX directory mode bits required")
    def test_empty_readonly_git_placeholder_does_not_block_store(self):
        parent = self.tmp_root / "boundary"
        marker = parent / ".git"
        marker.mkdir(parents=True)
        marker.chmod(0o555)
        store = parent / "memory"
        try:
            self.run_cli("init", "--mode", "personal", store=store)
            self.run_cli("status", store=store)
            self.assertEqual(list(marker.iterdir()), [])
            blocked = marker / "memory"
            err = self.run_cli("status", store=blocked, expect=2)
            self.assertIn("Refusing", err["error"])
            self.assertFalse(blocked.exists())
        finally:
            marker.chmod(0o755)
        (marker / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        marker.chmod(0o555)
        try:
            self.assertIn("Refusing", self.run_cli("status", store=store, expect=2)["error"])
        finally:
            marker.chmod(0o755)

    def test_path_inspection_errors_fail_closed_and_report_actual_reason(self):
        spec = importlib.util.spec_from_file_location("framecraft_feedback_path_test", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for exc in (PermissionError(13, "Permission denied"), OSError(5, "I/O error")):
            with self.subTest(error=exc):
                with mock.patch.object(mod.os, "lstat", side_effect=exc):
                    with self.assertRaisesRegex(mod.FeedbackError, exc.strerror):
                        mod._is_reparse_or_symlink(self.store)
                    with self.assertRaisesRegex(mod.FeedbackError, exc.strerror):
                        mod._has_git_boundary(self.tmp_root / ".git", self.store)

    def test_store_root_link_rejected_with_explicit_target_hint(self):
        target = self.tmp_root / "target"
        target.mkdir()
        self.make_dir_link(self.store, target)
        try:
            err = self.run_cli("init", "--mode", "personal", store=self.store, expect=2)
            self.assertIn("symlink/junction as memory store root", err["error"])
            self.assertIn("FRAMECRAFT_MEMORY_DIR", err["error"])
            self.assertEqual(list(target.iterdir()), [])
            # Explicitly choosing the real destination is the supported route.
            env = dict(os.environ, FRAMECRAFT_MEMORY_DIR=str(target))
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "init", "--mode", "personal"],
                capture_output=True, text=True, encoding="utf-8", env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
        finally:
            if self.store.is_symlink():
                self.store.unlink()
            else:
                self.store.rmdir()

    def test_git_boundary_link_is_never_an_inert_placeholder(self):
        parent = self.tmp_root / "linked_boundary"
        target = self.tmp_root / "empty"
        target.mkdir()
        marker = parent / ".git"
        self.make_dir_link(marker, target)
        try:
            self.assertIn("Refusing", self.run_cli("status", store=parent / "memory", expect=2)["error"])
            if marker.is_symlink():
                target.rmdir()
                self.assertIn("Refusing", self.run_cli("status", store=parent / "memory", expect=2)["error"])
        finally:
            if marker.is_symlink():
                marker.unlink()
            else:
                marker.rmdir()

    def test_dangling_store_root_link_is_not_followed(self):
        target = self.tmp_root / "missing_target"
        target.mkdir()
        self.make_dir_link(self.store, target)
        try:
            if not self.store.is_symlink():
                self.skipTest("Dangling symlink test requires symlink privilege")
            target.rmdir()
            err = self.run_cli("init", "--mode", "personal", store=self.store, expect=2)
            self.assertIn("symlink/junction as memory store root", err["error"])
            self.assertFalse(target.exists())
        finally:
            if self.store.is_symlink():
                self.store.unlink()
            else:
                self.store.rmdir()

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
                "source": "verified_media",
                "comparable": True,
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
            comparable=False,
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

    # P0-01: generated markdown carries ownership marker; forget preserves unowned .md/.jsonl files.
    def test_p0_01_managed_markers_and_forget_ownership_verification(self):
        self.run_cli("init", "--mode", "personal")
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "scope": {"project": "p1", "shot": "S01"},
                "observation": "managed fact",
            },
        )
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "managed preference",
                "user_confirmed": True,
            },
        )
        state_md = self.store / "projects" / "p1" / "state.md"
        prefs_md = self.store / "profiles" / "default" / "preferences.md"
        marker = "<!-- framecraft-managed:v1 -->"
        self.assertEqual(state_md.read_text(encoding="utf-8").splitlines()[0], marker)
        self.assertEqual(prefs_md.read_text(encoding="utf-8").splitlines()[0], marker)

        # Unowned markdown at managed paths must survive forget --all untouched.
        state_md.write_text("# user-owned state notes\n", encoding="utf-8")
        prefs_md.write_text("# user-owned preferences notes\n", encoding="utf-8")
        res = self.run_cli("forget", "--all")
        self.assertTrue(res["ok"])
        self.assertEqual(state_md.read_text(encoding="utf-8"), "# user-owned state notes\n")
        self.assertEqual(prefs_md.read_text(encoding="utf-8"), "# user-owned preferences notes\n")

        # Unowned JSONL at managed paths must survive; empty/managed JSONL may be deleted.
        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        obs_path.write_text('{"note": "unrelated user jsonl"}\n', encoding="utf-8")
        self.run_cli("forget", "--dimension", "skin")
        self.assertTrue(obs_path.is_file())
        self.assertEqual(obs_path.read_text(encoding="utf-8"), '{"note": "unrelated user jsonl"}\n')
        self.run_cli("forget", "--all")
        self.assertTrue(obs_path.is_file())

        p2 = self.store / "projects" / "p2"
        p2.mkdir(parents=True)
        unowned_fb = p2 / "feedback.jsonl"
        unowned_fb.write_text('{"unrelated": true}\n', encoding="utf-8")
        empty_trials = p2 / "trials.jsonl"
        empty_trials.write_text("", encoding="utf-8")
        self.run_cli("forget", "--project", "p2")
        self.assertTrue(unowned_fb.is_file())
        self.assertEqual(unowned_fb.read_text(encoding="utf-8"), '{"unrelated": true}\n')
        self.assertFalse(empty_trials.exists())

    # P1-01: fixed-point cascade scrubs multi-source refs, recursive derived prefs, and conflicts.
    def test_p1_01_recursive_cascade_and_multi_source_forgetting(self):
        self.run_cli("init", "--mode", "personal")
        e1 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "id": "ev_p1_custom",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "evidence in p1",
            },
        )["record"]
        e2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "id": "ev_p2_keep",
                "scope": {"project": "p2", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "active evidence in p2",
            },
        )["record"]
        e_rev = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "id": "ev_p2_revoked",
                "scope": {"project": "p2", "shot": "S02", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "revoked evidence in p2",
            },
        )["record"]
        self.run_cli("undo", "--id", e_rev["id"])

        pref_single = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_single",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "single-source rule",
                "evidence_ids": [e1["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_keep = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_multi_keep",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "multi-source surviving rule",
                "evidence_ids": [e1["id"], e2["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_dead = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_multi_dead",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "multi-source dead rule",
                "evidence_ids": [e1["id"], e_rev["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_child = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_child",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "child of single",
                "evidence_ids": [pref_single["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_grandchild = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_grandchild",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "grandchild of single",
                "evidence_ids": [pref_child["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_conflict = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_conflict",
                "dimension": "lighting_dark_side",
                "polarity": "positive",
                "applies_to": {"medium": "photoreal"},
                "rule": "conflict rule",
                "user_confirmed": True,
            },
        )["record"]
        conflict_ev = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "id": "rej_p1_conflict",
                "scope": {"project": "p1", "shot": "S03", "medium": "photoreal"},
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "conflict in p1",
            },
        )
        self.assertIn(pref_conflict["id"], conflict_ev.get("paused_conflicting_preferences", []))

        deleted = self.run_cli("forget", "--project", "p1")
        deleted_ids = set(deleted["deleted_ids"])
        for rid in (
            e1["id"],
            conflict_ev["record"]["id"],
            pref_single["id"],
            pref_child["id"],
            pref_grandchild["id"],
        ):
            self.assertIn(rid, deleted_ids)
        self.assertNotIn(pref_keep["id"], deleted_ids)
        self.assertNotIn(pref_conflict["id"], deleted_ids)
        # pref_dead still traces to e_rev on disk (revoked raw evidence is a structural root),
        # so it survives physically, scrubbed of the deleted e1 ref and marked revoked by recompute.
        self.assertNotIn(pref_dead["id"], deleted_ids)

        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        raw = obs_path.read_text(encoding="utf-8")
        for rid in (
            e1["id"],
            conflict_ev["record"]["id"],
            pref_single["id"],
            pref_child["id"],
            pref_grandchild["id"],
        ):
            self.assertNotIn(rid, raw)
        records = [json.loads(line) for line in raw.splitlines() if line.strip()]
        by_id = {r["id"]: r for r in records}
        self.assertEqual(by_id[pref_keep["id"]]["source_evidence_ids"], [e2["id"]])
        self.assertEqual(by_id[pref_dead["id"]]["source_evidence_ids"], [e_rev["id"]])
        self.assertEqual(by_id[pref_dead["id"]]["status"], "revoked")
        self.assertEqual(by_id[pref_conflict["id"]]["status"], "confirmed")
        self.assertEqual(by_id[pref_conflict["id"]]["conflict_event_ids"], [])

    # P1-02: deleted custom IDs are hashed into retired_id_hashes and can never be reused.
    def test_p1_02_retired_custom_id_hashes_never_reused(self):
        self.run_cli("init", "--mode", "personal")
        auto = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "auto id"},
        )["record"]
        self.assertEqual(auto["id"], "fb_001")
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "id": "custom_del_1", "observation": "custom"},
        )
        self.run_cli("forget", "--id", "custom_del_1")
        settings_path = self.store / "settings.json"
        settings_text = settings_path.read_text(encoding="utf-8")
        settings = json.loads(settings_text)
        digest = hashlib.sha256(b"custom_del_1").hexdigest()
        self.assertIn(digest, settings["retired_id_hashes"])
        self.assertNotIn("custom_del_1", settings_text)

        err = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "id": "custom_del_1", "observation": "reuse"},
            expect=2,
        )
        self.assertIn("deleted", err["error"].lower())
        self.assertIn("reuse", err["error"].lower())
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "id": "custom_ok_2", "observation": "still allowed"},
        )

        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "id": "custom_all_del", "observation": "deleted by all"},
        )
        self.run_cli("forget", "--all")
        settings_after = json.loads(settings_path.read_text(encoding="utf-8"))
        self.assertEqual(settings_after["mode"], "personal")
        self.assertIn("next_seq", settings_after)
        self.assertIn("id_counters", settings_after)
        self.assertIn("retired_id_hashes", settings_after)
        self.assertIn(hashlib.sha256(b"custom_all_del").hexdigest(), settings_after["retired_id_hashes"])
        self.assertNotIn("custom_all_del", settings_path.read_text(encoding="utf-8"))

        err_all = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "id": "custom_all_del", "observation": "reuse after all"},
            expect=2,
        )
        self.assertIn("deleted", err_all["error"].lower())
        new_auto = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "counter preserved"},
        )["record"]
        self.assertEqual(new_auto["id"], "fb_002")

    # P1-04: project mode requires authorized projects and never treats empty auth as wildcard.
    def test_p1_04_project_mode_empty_authorization_is_rejected(self):
        err = self.run_cli("init", "--mode", "project", expect=2)
        self.assertIn("--project", err["error"])
        err_replace = self.run_cli("init", "--mode", "project", "--replace-projects", expect=2)
        self.assertIn("--project", err_replace["error"])

        self.run_cli("init", "--mode", "project", "--project", "p1")
        kept = self.run_cli("init", "--mode", "project")
        self.assertEqual(kept["settings"]["authorized_projects"], ["p1"])
        replaced = self.run_cli("init", "--mode", "project", "--replace-projects", "--project", "p2")
        self.assertEqual(replaced["settings"]["authorized_projects"], ["p2"])
        bad_replace = self.run_cli("init", "--mode", "project", "--replace-projects", expect=2)
        self.assertIn("--project", bad_replace["error"])
        settings_now = json.loads((self.store / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings_now["authorized_projects"], ["p2"])

        settings_now["mode"] = "project"
        settings_now["authorized_projects"] = []
        (self.store / "settings.json").write_text(
            json.dumps(settings_now, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        rec_err = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "should be rejected",
            },
            expect=2,
        )
        self.assertIn("authorized_projects", rec_err["error"])
        recall_err = self.run_cli("recall", "--project", "p1", expect=2)
        self.assertIn("authorized_projects", recall_err["error"])
        recall_plain_err = self.run_cli("recall", expect=2)
        self.assertIn("authorized_projects", recall_plain_err["error"])
        recall_ignore_err = self.run_cli("recall", "--ignore-memory", expect=2)
        self.assertIn("authorized_projects", recall_ignore_err["error"])

    # P1-05: structured sensitive field keys with non-empty values are blocked.
    def test_p1_05_sensitive_field_key_names_blocked(self):
        self.run_cli("init", "--mode", "personal")
        sensitive_keys = [
            "api_key",
            "apikey",
            "X-API-Key",
            "x_api_key",
            "authorization",
            "access_token",
            "token",
            "secret",
            "client_secret",
            "secret_key",
            "password",
            "sig",
            "signature",
            "cookie",
            "credential",
        ]
        for key in sensitive_keys:
            payload = {"kind": "observation", "observation": "safe text", key: "non-empty-secret"}
            err = self.run_cli("record", "--stdin", stdin_obj=payload, expect=2)
            self.assertFalse(err["ok"])
            self.assertIn("Blocked sensitive payload", err["error"])

        nested_err = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "scope": {"project": "p1", "shot": "S01", "access_token": "abc123"},
                "dimension": "skin",
                "observation": "nested sensitive key",
            },
            expect=2,
        )
        self.assertIn("Blocked sensitive payload", nested_err["error"])

        ok = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "observation",
                "observation": "empty sensitive fields are harmless",
                "token": "",
                "password": None,
                "cookie": [],
            },
        )
        self.assertTrue(ok["ok"])

    # P1-06: read-only recall treats paused_conflict prefs as recoverable when conflicts expired/revoked.
    def test_p1_06_recall_readonly_conflict_recovery(self):
        self.run_cli("init", "--mode", "personal")
        pref = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_expire_conflict",
                "dimension": "lighting_dark_side",
                "polarity": "positive",
                "applies_to": {"medium": "photoreal", "use": "portrait"},
                "rule": "expiring conflict rule",
                "user_confirmed": True,
            },
        )["record"]
        opp = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "id": "rej_expiring",
                "scope": {"project": "p1", "shot": "S01", "medium": "photoreal", "use": "portrait"},
                "dimension": "lighting_dark_side",
                "polarity": "negative",
                "observation": "opposite evidence expires",
                "expires": "2026-12-31",
            },
        )
        self.assertIn(pref["id"], opp.get("paused_conflicting_preferences", []))
        self.assertEqual(
            self.run_cli("recall", "--medium", "photoreal", "--use", "portrait")["soft_preferences"],
            [],
        )

        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        obs_bytes_before = obs_path.read_bytes()
        before = self.snapshot_tree(self.store)
        recovered = self.run_cli(
            "recall",
            "--medium",
            "photoreal",
            "--use",
            "portrait",
            as_of="2027-01-05",
        )
        self.assertEqual([r["id"] for r in recovered["soft_preferences"]], [pref["id"]])
        recovered_pref = recovered["soft_preferences"][0]
        self.assertEqual(recovered_pref["status"], "confirmed")
        self.assertEqual(recovered_pref["effective_status"], "confirmed")
        self.assertEqual(recovered_pref["stored_status"], "paused_conflict")
        self.assertEqual(before, self.snapshot_tree(self.store))
        self.assertEqual(obs_path.read_bytes(), obs_bytes_before)
        pref_records = [
            json.loads(line)
            for line in (self.store / "profiles" / "default" / "observations.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        disk_pref = next(r for r in pref_records if r["id"] == pref["id"])
        self.assertEqual(disk_pref["status"], "paused_conflict")

        pref2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_revoked_conflict",
                "dimension": "skin",
                "polarity": "positive",
                "applies_to": {"medium": "photoreal"},
                "rule": "revoked conflict rule",
                "user_confirmed": True,
            },
        )["record"]
        opp2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "id": "rej_to_revoke",
                "scope": {"project": "p2", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "polarity": "negative",
                "observation": "will be manually revoked",
            },
        )
        self.assertIn(pref2["id"], opp2.get("paused_conflicting_preferences", []))
        fb2 = self.store / "projects" / "p2" / "feedback.jsonl"
        recs = [json.loads(line) for line in fb2.read_text(encoding="utf-8").splitlines() if line.strip()]
        for rec in recs:
            if rec["id"] == "rej_to_revoke":
                rec["status"] = "revoked"
        fb2.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in recs) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        before2 = self.snapshot_tree(self.store)
        recovered2 = self.run_cli("recall", "--medium", "photoreal")
        self.assertIn(pref2["id"], [r["id"] for r in recovered2["soft_preferences"]])
        recovered2_pref = next(
            r for r in recovered2["soft_preferences"] if r["id"] == pref2["id"]
        )
        self.assertEqual(recovered2_pref["status"], "confirmed")
        self.assertEqual(recovered2_pref["effective_status"], "confirmed")
        self.assertEqual(recovered2_pref["stored_status"], "paused_conflict")
        self.assertEqual(before2, self.snapshot_tree(self.store))

        pref3 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "pref_own_expired",
                "dimension": "color_grading",
                "polarity": "positive",
                "applies_to": {"medium": "watercolor"},
                "rule": "own expiry blocks recovery",
                "user_confirmed": True,
                "expires": "2026-12-31",
            },
        )["record"]
        opp3 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "rejection",
                "id": "rej_watercolor",
                "scope": {"project": "p3", "shot": "S01", "medium": "watercolor"},
                "dimension": "color_grading",
                "polarity": "negative",
                "observation": "expiring opposite",
                "expires": "2026-12-31",
            },
        )
        self.assertIn(pref3["id"], opp3.get("paused_conflicting_preferences", []))
        expired_own = self.run_cli("recall", "--medium", "watercolor", as_of="2027-01-05")
        self.assertNotIn(pref3["id"], [r["id"] for r in expired_own["soft_preferences"]])

    # P1-07: strict medium/use/genre threshold matching and anonymous evidence collapse.
    def test_p1_07_strict_threshold_matching_and_anonymous_work_group(self):
        self.run_cli("init", "--mode", "personal")

        def rejection(scope: dict, dimension: str, observation: str, **extra):
            payload = {
                "kind": "rejection",
                "scope": scope,
                "dimension": dimension,
                "observation": observation,
            }
            payload.update(extra)
            return self.run_cli("record", "--stdin", stdin_obj=payload)

        r1 = rejection(
            {"project": "p1", "shot": "G1", "medium": "photoreal", "use": "portrait", "genre": "editorial"},
            "genre_dim",
            "genre one",
        )
        self.assertEqual(r1["threshold"]["distinct_works"], 1)
        r2 = rejection(
            {"project": "p1", "shot": "G2", "medium": "photoreal", "use": "portrait"},
            "genre_dim",
            "genre missing",
        )
        self.assertEqual(r2["threshold"]["distinct_works"], 1)
        self.assertEqual(r2["threshold"]["threshold_stage"], "single_case")
        r3 = rejection(
            {"project": "p1", "shot": "G3", "medium": "photoreal", "use": "portrait", "genre": "editorial"},
            "genre_dim",
            "genre three",
        )
        self.assertEqual(r3["threshold"]["distinct_works"], 2)
        self.assertEqual(r3["threshold"]["threshold_stage"], "candidate_hypothesis")
        self.assertIn(r1["record"]["id"], r3["threshold"]["evidence_ids"])
        self.assertNotIn(r2["record"]["id"], r3["threshold"]["evidence_ids"])

        u1 = rejection(
            {"project": "p1", "shot": "U1", "medium": "photoreal", "use": "portrait"},
            "use_dim",
            "use one",
        )
        self.assertEqual(u1["threshold"]["distinct_works"], 1)
        u2 = rejection(
            {"project": "p1", "shot": "U2", "medium": "photoreal"},
            "use_dim",
            "use missing one",
        )
        self.assertEqual(u2["threshold"]["distinct_works"], 1)
        self.assertNotIn(u1["record"]["id"], u2["threshold"]["evidence_ids"])
        u3 = rejection(
            {"project": "p1", "shot": "U3", "medium": "photoreal"},
            "use_dim",
            "use missing two",
        )
        self.assertEqual(u3["threshold"]["distinct_works"], 2)

        a1 = rejection(
            {"medium": "photoreal"},
            "anon_dim",
            "anon candidate A",
            candidate="cand_A",
        )
        self.assertEqual(a1["threshold"]["distinct_works"], 1)
        a2 = rejection(
            {"medium": "photoreal"},
            "anon_dim",
            "anon candidate B",
            candidate="cand_B",
        )
        self.assertEqual(a2["threshold"]["distinct_works"], 1)
        self.assertEqual(a2["threshold"]["threshold_stage"], "single_case")
        a3 = rejection(
            {"project": "p1", "medium": "photoreal"},
            "anon_dim",
            "project without shot also anon",
            candidate="cand_C",
        )
        self.assertEqual(a3["threshold"]["distinct_works"], 1)
        self.assertEqual(a3["threshold"]["threshold_stage"], "single_case")

        w1 = rejection(
            {"project": "p1", "shot": "W1", "work_id": "work_alpha", "medium": "photoreal"},
            "anon_dim",
            "work id one",
        )
        self.assertEqual(w1["threshold"]["distinct_works"], 2)
        w2 = rejection(
            {"project": "p1", "shot": "W2", "work_id": "work_alpha", "medium": "photoreal"},
            "anon_dim",
            "work id same",
        )
        self.assertEqual(w2["threshold"]["distinct_works"], 2)
        s1 = rejection(
            {"project": "p2", "shot": "S1", "medium": "photoreal"},
            "anon_dim",
            "project plus shot",
        )
        self.assertEqual(s1["threshold"]["distinct_works"], 3)

    # P1-08/P1-N01/P2-03: conservative trials, per-(shot, asset, dim) stop-loss, recall --asset.
    def test_p1_08_trial_conservative_defaults_asset_grouping_and_recall_filter(self):
        self.run_cli("init", "--mode", "personal")

        def trial(scope: dict, dimension: str, expect: int = 0, **fields):
            payload = {
                "kind": "trial",
                "scope": {"project": "p1", **scope},
                "dimension": dimension,
                "baseline_o": "O1",
                "candidate_c": "C0",
                "variable_changed": "angle",
                "outcome": "no_change",
            }
            payload.update(fields)
            return self.run_cli("record", "--stdin", stdin_obj=payload, expect=expect)

        default_res = trial({"shot": "S01", "asset": "CHAR_A"}, "hands_anatomy")
        self.assertEqual(default_res["record"]["source"], "unspecified")
        self.assertIs(default_res["record"]["comparable"], False)
        self.assertEqual(default_res["stop_loss"]["asset"], "CHAR_A")
        self.assertEqual(default_res["stop_loss"]["consecutive_failures"], 0)
        self.assertFalse(default_res["stop_loss"]["stop_loss_triggered"])

        bad_comparable = trial(
            {"shot": "S01", "asset": "CHAR_A"},
            "hands_anatomy",
            expect=2,
            comparable=True,
        )
        self.assertFalse(bad_comparable["ok"])
        self.assertIn("verified_media", bad_comparable["error"])
        bad_source = trial(
            {"shot": "S01", "asset": "CHAR_A"},
            "hands_anatomy",
            expect=2,
            source="user_explained",
            comparable=True,
        )
        self.assertFalse(bad_source["ok"])
        self.assertIn("verified_media", bad_source["error"])

        media_no_comp = trial(
            {"shot": "S01", "asset": "CHAR_A"},
            "hands_anatomy",
            source="verified_media",
            candidate_c="C1",
            variable_changed="angle",
        )
        self.assertIs(media_no_comp["record"]["comparable"], False)
        self.assertEqual(media_no_comp["stop_loss"]["consecutive_failures"], 0)

        c1 = trial(
            {"shot": "S01", "asset": "CHAR_A"},
            "hands_anatomy",
            source="verified_media",
            comparable=True,
            candidate_c="C2",
            variable_changed="angle",
            outcome="no_change",
        )
        self.assertEqual(c1["stop_loss"]["asset"], "CHAR_A")
        self.assertEqual(c1["stop_loss"]["consecutive_failures"], 1)
        self.assertFalse(c1["stop_loss"]["stop_loss_triggered"])

        c2 = trial(
            {"shot": "S01", "asset": "CHAR_B"},
            "hands_anatomy",
            source="verified_media",
            comparable=True,
            candidate_c="C3",
            variable_changed="lighting",
            outcome="regressed",
        )
        self.assertEqual(c2["stop_loss"]["asset"], "CHAR_B")
        self.assertEqual(c2["stop_loss"]["consecutive_failures"], 1)
        self.assertFalse(c2["stop_loss"]["stop_loss_triggered"])

        c3 = trial(
            {"shot": "S01"},
            "hands_anatomy",
            source="verified_media",
            comparable=True,
            candidate_c="C4",
            variable_changed="color",
            outcome="no_change",
        )
        self.assertEqual(c3["stop_loss"]["asset"], "_scene")
        self.assertEqual(c3["stop_loss"]["consecutive_failures"], 1)
        self.assertFalse(c3["stop_loss"]["stop_loss_triggered"])

        c4 = trial(
            {"shot": "S01", "asset": "CHAR_A"},
            "hands_anatomy",
            source="verified_media",
            comparable=True,
            candidate_c="C5",
            variable_changed="lighting",
            outcome="regressed",
        )
        self.assertEqual(c4["stop_loss"]["asset"], "CHAR_A")
        self.assertEqual(c4["stop_loss"]["consecutive_failures"], 2)
        self.assertTrue(c4["stop_loss"]["stop_loss_triggered"])
        self.assertEqual(c4["stop_loss"]["failed_variables"], ["angle", "lighting"])

        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "scope": {"project": "p1", "shot": "S01", "asset": "CHAR_A"},
                "observation": "fact A",
            },
        )
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "scope": {"project": "p1", "shot": "S01", "asset": "CHAR_B"},
                "observation": "fact B",
            },
        )
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "scope": {"project": "p1", "shot": "S01"},
                "observation": "fact general",
            },
        )
        hit_a = self.run_cli("recall", "--project", "p1", "--shot", "S01", "--asset", "CHAR_A")
        self.assertEqual(
            [r["observation"] for r in hit_a["project_state"]["confirmed_facts"]],
            ["fact A"],
        )
        key_a = json.dumps(["S01", "CHAR_A", "hands_anatomy"], ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(
            list(hit_a["project_state"]["stop_loss"].keys()),
            [key_a],
        )
        sl_a = hit_a["project_state"]["stop_loss"][key_a]
        self.assertEqual(sl_a["asset"], "CHAR_A")
        self.assertEqual(sl_a["consecutive_failures"], 2)
        self.assertTrue(sl_a["stop_loss_triggered"])

        hit_b = self.run_cli("recall", "--project", "p1", "--shot", "S01", "--asset", "CHAR_B")
        self.assertEqual(
            [r["observation"] for r in hit_b["project_state"]["confirmed_facts"]],
            ["fact B"],
        )
        key_b = json.dumps(["S01", "CHAR_B", "hands_anatomy"], ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(
            list(hit_b["project_state"]["stop_loss"].keys()),
            [key_b],
        )
        sl_b = hit_b["project_state"]["stop_loss"][key_b]
        self.assertEqual(sl_b["asset"], "CHAR_B")
        self.assertEqual(sl_b["consecutive_failures"], 1)
        self.assertFalse(sl_b["stop_loss_triggered"])

    # P1-10: OS process-level lock on persistent .lock; crash auto-release; conservative Windows PID check.
    def test_p1_10_os_file_lock_persistent_release_and_pid_fallback(self):
        spec = importlib.util.spec_from_file_location("framecraft_feedback_lock_test", SCRIPT)
        self.assertIsNotNone(spec)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.run_cli("init", "--mode", "personal")
        lock = self.store / ".lock"

        acquire_code = "\n".join(
            [
                "import importlib.util, sys",
                "from pathlib import Path",
                "spec = importlib.util.spec_from_file_location('fb_mod', sys.argv[1])",
                "mod = importlib.util.module_from_spec(spec)",
                "spec.loader.exec_module(mod)",
                "try:",
                "    with mod.store_lock(Path(sys.argv[2]), timeout_s=0.1):",
                "        print('acquired')",
                "except mod.FeedbackError:",
                "    print('blocked')",
            ]
        )

        with mod.store_lock(self.store, timeout_s=1.0):
            self.assertTrue(lock.is_file())
            self.assertGreaterEqual(lock.stat().st_size, 1)
            blocked = subprocess.run(
                [sys.executable, "-c", acquire_code, str(SCRIPT), str(self.store)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                check=False,
            )
            self.assertEqual(blocked.stdout.strip(), "blocked", blocked.stderr)
        # Persistent lock file remains after unlock (never unlinked while contended).
        self.assertTrue(lock.is_file())
        acquired = subprocess.run(
            [sys.executable, "-c", acquire_code, str(SCRIPT), str(self.store)],
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )
        self.assertEqual(acquired.stdout.strip(), "acquired", acquired.stderr)

        crash_code = "\n".join(
            [
                "import importlib.util, os, sys",
                "from pathlib import Path",
                "spec = importlib.util.spec_from_file_location('fb_mod', sys.argv[1])",
                "mod = importlib.util.module_from_spec(spec)",
                "spec.loader.exec_module(mod)",
                "with mod.store_lock(Path(sys.argv[2]), timeout_s=1.0):",
                "    print('locked', flush=True)",
                "    os._exit(9)",
            ]
        )
        crashed = subprocess.Popen(
            [sys.executable, "-c", crash_code, str(SCRIPT), str(self.store)],
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        out, err = crashed.communicate(timeout=10)
        self.assertEqual(crashed.returncode, 9, f"stdout={out}\nstderr={err}")
        self.assertEqual(out.strip(), "locked", err)
        # Kernel released the crashed owner's lock automatically.
        with mod.store_lock(self.store, timeout_s=1.0):
            self.assertTrue(lock.is_file())

        # Windows PID branch exception must conservatively report alive, never os.kill fallback.
        original_os = mod.os
        original_ctypes = sys.modules.get("ctypes")

        class BrokenCtypes:
            @staticmethod
            def WinDLL(*args, **kwargs):
                raise OSError("simulated WinDLL failure")

        class FakeWindowsOS:
            name = "nt"

            @staticmethod
            def kill(*args, **kwargs):
                raise AssertionError("os.kill must not be used on Windows fallback")

        mod.os = FakeWindowsOS()
        sys.modules["ctypes"] = BrokenCtypes
        try:
            self.assertTrue(mod._pid_is_alive(424242))
        finally:
            mod.os = original_os
            if original_ctypes is None:
                sys.modules.pop("ctypes", None)
            else:
                sys.modules["ctypes"] = original_ctypes

    # P1-10: concurrent child processes recording simultaneously never lose/corrupt JSONL.
    def test_p1_10_multiprocess_concurrent_records_no_loss(self):
        self.run_cli("init", "--mode", "personal")
        count = 6
        start_at = time.time() + 1.0
        wrapper = "\n".join(
            [
                "import subprocess, sys, time",
                "delay = float(sys.argv[1]) - time.time()",
                "if delay > 0:",
                "    time.sleep(delay)",
                "proc = subprocess.run([sys.executable, sys.argv[2], '--store', sys.argv[3], "
                "'--as-of', '2026-12-17', 'record', '--json', sys.argv[4]], "
                "text=True, encoding='utf-8', capture_output=True)",
                "sys.stdout.write(proc.stdout)",
                "sys.stderr.write(proc.stderr)",
                "sys.exit(proc.returncode)",
            ]
        )
        procs: list[subprocess.Popen[str]] = []
        for i in range(count):
            payload = json.dumps(
                {"kind": "observation", "observation": f"concurrent write {i}"},
                ensure_ascii=True,
            )
            procs.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        wrapper,
                        str(start_at),
                        str(SCRIPT),
                        str(self.store),
                        payload,
                    ],
                    text=True,
                    encoding="utf-8",
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
            )
        records = []
        for proc in procs:
            out, err = proc.communicate(timeout=30)
            self.assertEqual(proc.returncode, 0, f"stdout={out}\nstderr={err}")
            records.append(json.loads(out)["record"])
        self.assertEqual(len(records), count)
        ids = [r["id"] for r in records]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            sorted(r["observation"] for r in records),
            sorted(f"concurrent write {i}" for i in range(count)),
        )
        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        parsed = [
            json.loads(line)
            for line in obs_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(parsed), count)
        self.assertEqual({r["id"] for r in parsed}, set(ids))
        for rec in parsed:
            self.assertEqual(rec["v"], 1)
            self.assertEqual(rec["kind"], "observation")
            self.assertTrue(rec["id"].strip())
        settings_data = json.loads((self.store / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings_data["next_seq"], count + 1)
        self.assertTrue((self.store / ".lock").is_file())

    # R3-01: strict managed JSONL identity/types and empty handling preserve unrelated files.
    def test_r3_01_managed_jsonl_strict_types_identity_and_empty_handling(self):
        self.run_cli("init", "--mode", "personal")

        p_empty = self.store / "projects" / "p_empty"
        p_empty.mkdir(parents=True)
        empty_trials = p_empty / "trials.jsonl"
        empty_trials.write_bytes(b"")
        self.run_cli("forget", "--project", "p_empty")
        self.assertFalse(empty_trials.exists())

        p_ws = self.store / "projects" / "p_ws"
        p_ws.mkdir(parents=True)
        ws_trials = p_ws / "trials.jsonl"
        ws_bytes = b"   \n\t\n"
        ws_trials.write_bytes(ws_bytes)
        self.run_cli("forget", "--project", "p_ws")
        self.assertTrue(ws_trials.is_file())
        self.assertEqual(ws_trials.read_bytes(), ws_bytes)

        bad_samples = [
            '{"v": true, "id": "x1", "kind": "observation", "observation": "bool version"}',
            '{"v": 1.0, "id": "x2", "kind": "observation", "observation": "float version"}',
            '{"v": 1, "id": "", "kind": "observation", "observation": "blank id"}',
            '{"v": 1, "kind": "observation", "observation": "missing id"}',
            '{"v": 1, "id": "x3", "kind": 123}',
            '{"v": 1, "id": "x4", "kind": "not_a_kind"}',
        ]
        for idx, sample in enumerate(bad_samples):
            project_id = f"p_bad_{idx}"
            pdir = self.store / "projects" / project_id
            pdir.mkdir(parents=True)
            fpath = pdir / "feedback.jsonl"
            valid = '{"v": 1, "id": "ok_%d", "kind": "observation", "observation": "valid header"}' % idx
            raw = (valid + "\n" + sample + "\n").encode("utf-8")
            fpath.write_bytes(raw)
            self.run_cli("forget", "--project", project_id)
            self.assertTrue(fpath.is_file(), project_id)
            self.assertEqual(fpath.read_bytes(), raw, project_id)

    # R3-02: auto allocation skips retired_id_hashes for all prefixes and after forget --all.
    def test_r3_02_auto_allocation_skips_retired_ids_all_prefixes(self):
        self.run_cli("init", "--mode", "personal")
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "id": "fb_001", "observation": "custom fb"},
        )
        self.run_cli("forget", "--id", "fb_001")
        auto_obs = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "auto fb"},
        )["record"]
        self.assertEqual(auto_obs["id"], "fb_002")

        for rid in ("pref_001", "pref_002"):
            self.run_cli(
                "record",
                "--stdin",
                stdin_obj={
                    "kind": "preference",
                    "id": rid,
                    "dimension": "skin",
                    "applies_to": {"medium": "photoreal"},
                    "rule": f"custom {rid}",
                },
            )
            self.run_cli("forget", "--id", rid)
        auto_pref = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "auto pref",
            },
        )["record"]
        self.assertEqual(auto_pref["id"], "pref_003")

        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "id": "fact_001",
                "scope": {"project": "p1"},
                "observation": "custom fact",
            },
        )
        self.run_cli("forget", "--id", "fact_001")
        auto_fact = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "project_fact",
                "scope": {"project": "p1"},
                "observation": "auto fact",
            },
        )["record"]
        self.assertEqual(auto_fact["id"], "fact_002")

        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "trial",
                "id": "tr_001",
                "scope": {"project": "p1", "shot": "S01"},
                "dimension": "skin",
                "baseline_o": "O1",
                "candidate_c": "C1",
                "variable_changed": "v",
                "outcome": "no_change",
            },
        )
        self.run_cli("forget", "--id", "tr_001")
        auto_trial = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "trial",
                "scope": {"project": "p1", "shot": "S01"},
                "dimension": "skin",
                "baseline_o": "O1",
                "candidate_c": "C2",
                "variable_changed": "v",
                "outcome": "no_change",
            },
        )["record"]
        self.assertEqual(auto_trial["id"], "tr_002")

        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "provider_note",
                "id": "prov_001",
                "model": "m1",
                "observation": "custom prov",
            },
        )
        self.run_cli("forget", "--id", "prov_001")
        auto_prov = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "provider_note",
                "model": "m1",
                "observation": "auto prov",
            },
        )["record"]
        self.assertEqual(auto_prov["id"], "prov_002")

        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "id": "fb_003", "observation": "custom fb ahead"},
        )
        self.run_cli("forget", "--id", "fb_003")
        self.run_cli("forget", "--all")
        after_all = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={"kind": "observation", "observation": "auto after all"},
        )["record"]
        self.assertEqual(after_all["id"], "fb_004")

    # R3-03: stop-loss grouping keys use canonical JSON array encoding (no :: collisions).
    def test_r3_03_stop_loss_key_encoding_avoids_delimiter_collisions(self):
        self.run_cli("init", "--mode", "personal")

        def record_trial(shot: str, asset: str, candidate: str, variable: str):
            return self.run_cli(
                "record",
                "--stdin",
                stdin_obj={
                    "kind": "trial",
                    "scope": {"project": "p_key", "shot": shot, "asset": asset},
                    "dimension": "d",
                    "baseline_o": "O1",
                    "candidate_c": candidate,
                    "variable_changed": variable,
                    "outcome": "no_change",
                    "source": "verified_media",
                    "comparable": True,
                },
            )

        r1 = record_trial("a::b", "c", "C1", "v1")
        r2 = record_trial("a", "b::c", "C2", "v2")
        self.assertEqual(r1["stop_loss"]["shot"], "a::b")
        self.assertEqual(r1["stop_loss"]["asset"], "c")
        self.assertEqual(r1["stop_loss"]["consecutive_failures"], 1)
        self.assertEqual(r2["stop_loss"]["shot"], "a")
        self.assertEqual(r2["stop_loss"]["asset"], "b::c")
        self.assertEqual(r2["stop_loss"]["consecutive_failures"], 1)

        key1 = json.dumps(["a::b", "c", "d"], ensure_ascii=False, separators=(",", ":"))
        key2 = json.dumps(["a", "b::c", "d"], ensure_ascii=False, separators=(",", ":"))
        self.assertNotEqual(key1, key2)
        for shot, asset, observation in (
            ("a::b", "c", "fact c"),
            ("a", "b::c", "fact b::c"),
        ):
            self.run_cli(
                "record",
                "--stdin",
                stdin_obj={
                    "kind": "project_fact",
                    "scope": {"project": "p_key", "shot": shot, "asset": asset},
                    "observation": observation,
                },
            )
        hit_c = self.run_cli("recall", "--project", "p_key", "--asset", "c")
        self.assertEqual(
            [r["observation"] for r in hit_c["project_state"]["confirmed_facts"]],
            ["fact c"],
        )
        self.assertEqual(list(hit_c["project_state"]["stop_loss"].keys()), [key1])
        self.assertEqual(hit_c["project_state"]["stop_loss"][key1]["consecutive_failures"], 1)

        hit_bc = self.run_cli("recall", "--project", "p_key", "--asset", "b::c")
        self.assertEqual(
            [r["observation"] for r in hit_bc["project_state"]["confirmed_facts"]],
            ["fact b::c"],
        )
        self.assertEqual(list(hit_bc["project_state"]["stop_loss"].keys()), [key2])
        self.assertEqual(hit_bc["project_state"]["stop_loss"][key2]["consecutive_failures"], 1)

    # R3-04: transitive derived-preference grounding survives partial deletion; cycles are removed.
    def test_r3_04_derived_preference_grounding_chain_and_cycle_cascade(self):
        self.run_cli("init", "--mode", "personal")
        ev_a = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "scope": {"project": "p_a", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "evidence A",
            },
        )["record"]
        ev_b = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "scope": {"project": "p_b", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "evidence B",
            },
        )["record"]
        pref1 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "P1 from A",
                "evidence_ids": [ev_a["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref2 = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "P2 from P1 and B",
                "evidence_ids": [pref1["id"], ev_b["id"]],
                "user_confirmed": True,
            },
        )["record"]
        self.assertEqual(pref1["status"], "confirmed")
        self.assertEqual(pref2["status"], "confirmed")

        deleted = self.run_cli("forget", "--id", ev_b["id"])
        self.assertEqual(deleted["deleted_ids"], [ev_b["id"]])
        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        records = {
            rec["id"]: rec
            for rec in (
                json.loads(line)
                for line in obs_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )
        }
        self.assertIn(pref1["id"], records)
        self.assertIn(pref2["id"], records)
        self.assertEqual(records[pref1["id"]]["source_evidence_ids"], [ev_a["id"]])
        self.assertEqual(records[pref2["id"]]["source_evidence_ids"], [pref1["id"]])
        self.assertEqual(records[pref1["id"]]["status"], "confirmed")
        self.assertEqual(records[pref2["id"]]["status"], "confirmed")

        undone = self.run_cli("undo", "--id", ev_a["id"])
        self.assertIn(pref1["id"], undone["invalidated_derived"])
        self.assertIn(pref2["id"], undone["invalidated_derived"])

        ev_other = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "scope": {"project": "p_cycle", "shot": "S01"},
                "dimension": "skin",
                "observation": "unrelated active evidence",
            },
        )["record"]
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "cyc_p1",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "cycle one",
                "evidence_ids": ["cyc_p2"],
                "user_confirmed": True,
            },
        )
        self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "cyc_p2",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "cycle two",
                "evidence_ids": ["cyc_p1"],
                "user_confirmed": True,
            },
        )
        # Force both cycle copies to confirmed on disk so reachability/cycle detection is what removes them.
        all_records = [
            json.loads(line)
            for line in obs_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        for rec in all_records:
            if rec.get("id") in {"cyc_p1", "cyc_p2"}:
                rec["status"] = "confirmed"
        obs_path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in all_records) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        cycle_deleted = self.run_cli("forget", "--id", ev_other["id"])
        self.assertIn("cyc_p1", cycle_deleted["deleted_ids"])
        self.assertIn("cyc_p2", cycle_deleted["deleted_ids"])
        remaining_ids = set()
        if obs_path.is_file():
            remaining_ids = {
                json.loads(line)["id"]
                for line in obs_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            }
        self.assertNotIn("cyc_p1", remaining_ids)
        self.assertNotIn("cyc_p2", remaining_ids)

    # R4-01/R4-02: targeted forget preserves revoked/expired prefs structurally grounded
    # in surviving raw evidence, scrubs dangling refs, and retires cascade-deleted IDs.
    def test_r4_01_forget_preserves_revoked_and_expired_grounded_preferences(self):
        self.run_cli("init", "--mode", "personal")
        obs_path = self.store / "profiles" / "default" / "observations.jsonl"

        ev_x = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "id": "r4_ev_x",
                "scope": {"project": "r4p", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "evidence X",
            },
        )["record"]
        ev_y = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "id": "r4_ev_y",
                "scope": {"project": "r4p", "shot": "S02", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "evidence Y",
            },
        )["record"]
        pref_a = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "r4_pref_a",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "A derives from X",
                "evidence_ids": [ev_x["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_b = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "r4_pref_b",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "B derives from A and Y",
                "evidence_ids": [pref_a["id"], ev_y["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_c = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "r4_pref_c",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "C revoked but backed by Y",
                "evidence_ids": [ev_y["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_e = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "r4_pref_e",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "E expired but backed by Y",
                "evidence_ids": [ev_y["id"]],
                "user_confirmed": True,
                "expires": "2026-01-01",
            },
        )["record"]
        self.run_cli("undo", "--id", pref_c["id"])

        deleted = self.run_cli("forget", "--id", ev_x["id"])
        self.assertEqual(set(deleted["deleted_ids"]), {ev_x["id"], pref_a["id"]})

        records = [
            json.loads(line)
            for line in obs_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        by_id = {rec["id"]: rec for rec in records}
        self.assertNotIn(ev_x["id"], by_id)
        self.assertNotIn(pref_a["id"], by_id)
        self.assertIn(pref_c["id"], by_id)
        self.assertEqual(by_id[pref_c["id"]]["status"], "revoked")
        self.assertEqual(by_id[pref_c["id"]]["source_evidence_ids"], [ev_y["id"]])
        self.assertIn(pref_e["id"], by_id)
        self.assertEqual(by_id[pref_e["id"]]["expires"], "2026-01-01")
        self.assertEqual(by_id[pref_e["id"]]["source_evidence_ids"], [ev_y["id"]])
        self.assertEqual(by_id[pref_b["id"]]["status"], "confirmed")
        self.assertEqual(by_id[pref_b["id"]]["source_evidence_ids"], [ev_y["id"]])

        removed = {ev_x["id"], pref_a["id"]}
        for rec in records:
            if rec.get("kind") != "preference":
                continue
            for field in ("source_evidence_ids", "conflict_event_ids"):
                refs = {str(x) for x in (rec.get(field) or [])}
                self.assertTrue(removed.isdisjoint(refs), f"{rec['id']}.{field}={refs}")

        settings = json.loads((self.store / "settings.json").read_text(encoding="utf-8"))
        retired = set(settings.get("retired_id_hashes", []))
        for rid in removed:
            self.assertIn(hashlib.sha256(rid.encode("utf-8")).hexdigest(), retired)

    def test_r4_02_cascade_scrubs_dangling_conflict_refs(self):
        self.run_cli("init", "--mode", "personal")
        obs_path = self.store / "profiles" / "default" / "observations.jsonl"
        ev_x = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "id": "r4b_ev_x",
                "scope": {"project": "r4bp", "shot": "S01", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "evidence X",
            },
        )["record"]
        ev_y = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "approval",
                "id": "r4b_ev_y",
                "scope": {"project": "r4bp", "shot": "S02", "medium": "photoreal"},
                "dimension": "skin",
                "observation": "evidence Y",
            },
        )["record"]
        pref_a = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "r4b_pref_a",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "A derives from X",
                "evidence_ids": [ev_x["id"]],
                "user_confirmed": True,
            },
        )["record"]
        pref_c = self.run_cli(
            "record",
            "--stdin",
            stdin_obj={
                "kind": "preference",
                "id": "r4b_pref_c",
                "dimension": "skin",
                "applies_to": {"medium": "photoreal"},
                "rule": "C revoked but backed by Y",
                "evidence_ids": [ev_y["id"]],
                "user_confirmed": True,
            },
        )["record"]
        self.run_cli("undo", "--id", pref_c["id"])

        records = [
            json.loads(line)
            for line in obs_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        for rec in records:
            if rec.get("id") == pref_c["id"]:
                rec["conflict_event_ids"] = [ev_x["id"], pref_a["id"]]
        obs_path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records) + "\n",
            encoding="utf-8",
            newline="\n",
        )

        deleted = self.run_cli("forget", "--id", ev_x["id"])
        self.assertEqual(set(deleted["deleted_ids"]), {ev_x["id"], pref_a["id"]})
        survivors = {
            rec["id"]: rec
            for rec in (
                json.loads(line)
                for line in obs_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )
        }
        self.assertNotIn(pref_a["id"], survivors)
        self.assertIn(pref_c["id"], survivors)
        self.assertEqual(survivors[pref_c["id"]]["status"], "revoked")
        self.assertEqual(survivors[pref_c["id"]]["source_evidence_ids"], [ev_y["id"]])
        self.assertEqual(survivors[pref_c["id"]]["conflict_event_ids"], [])

    # P2-06: protocol reference documents evidence identity, state transitions, trial rules, marker.
    def test_p2_06_protocol_doc_covers_required_details(self):
        doc = (ROOT / "skills" / "framecraft" / "references" / "feedback-learning.md").read_text(
            encoding="utf-8"
        )
        required = [
            "<!-- framecraft-managed:v1 -->",
            "scope.work_id",
            "scope.project",
            "scope.shot",
            "_anon",
            "candidate",
            "confirmed",
            "paused_conflict",
            "resume",
            "revoked",
            "verified_media",
            "(shot, asset, dimension)",
            "_scene",
            "retired_id_hashes",
            "state.md",
        ]
        for token in required:
            self.assertIn(token, doc, token)


if __name__ == "__main__":
    unittest.main()
