"""FFmpeg file-option compatibility must not hide decoding/filter failures."""
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


PATH = Path(__file__).resolve().parents[1] / "skills/video-prompt-reverse/scripts/probe_video.py"
SPEC = importlib.util.spec_from_file_location("probe_video_filter_compat", PATH)
probe_video = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe_video)


class FrameFilterCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.command = ["ffmpeg", "-/filter:v", "local file.filter"]

    def test_modern_file_option_used_without_retry(self):
        with patch.object(probe_video, "run", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            probe_video.run_frame_filter(self.command)
        run.assert_called_once_with(self.command, check=False)

    def test_legacy_parser_error_retries_exact_option_only(self):
        results = [subprocess.CompletedProcess([], 8, "", "Unrecognized option '/filter:v'."),
                   subprocess.CompletedProcess([], 0, "", "")]
        with patch.object(probe_video, "run", side_effect=results) as run:
            probe_video.run_frame_filter(self.command)
        self.assertEqual(run.call_count, 2)
        run.assert_called_with(["ffmpeg", "-filter_script:v", "local file.filter"], check=False)
        self.assertEqual(self.command[1], "-/filter:v")

    def test_unrelated_failure_reports_stderr_and_never_retries(self):
        with patch.object(probe_video, "run", return_value=subprocess.CompletedProcess(
                     [], 8, "", "Some filter option not found")) as run:
            with self.assertRaisesRegex(RuntimeError, "exit 8.*Some filter option not found"):
                probe_video.run_frame_filter(self.command)
        run.assert_called_once_with(self.command, check=False)

    def test_legacy_failure_reports_stderr(self):
        results = [subprocess.CompletedProcess([], 8, "", "Unrecognized option '/filter:v'."),
                   subprocess.CompletedProcess([], 1, "", "Invalid input")]
        with patch.object(probe_video, "run", side_effect=results):
            with self.assertRaisesRegex(RuntimeError, "exit 1.*Invalid input"):
                probe_video.run_frame_filter(self.command)
