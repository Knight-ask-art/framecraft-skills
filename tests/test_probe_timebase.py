"""Keep a delayed video track on the source clock without losing its last shot."""
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave


PROBE = Path(__file__).resolve().parents[1] / "skills/video-prompt-reverse/scripts/probe_video.py"


class ProbeTimebaseGuards(unittest.TestCase):
    def test_missing_or_rebased_offset_cannot_be_silently_assumed(self):
        verify = runpy.run_path(str(PROBE))["verify_video_start"]
        video = {"start_time": "6", "time_base": "1/12800"}
        verify(video, {"start_time": "5"}, 1.0)
        with self.assertRaisesRegex(ValueError, "cannot verify"):
            verify(video, {}, 1.0)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            verify(video, {"start_time": "5"}, 0.0)

    def test_audio_preroll_does_not_count_toward_minimum_first_shot(self):
        cuts = runpy.run_path(str(PROBE))["cut_decisions"]
        decisions = list(cuts([1.2, 1.8], 3.0, 0.5, video_start=1.0))
        self.assertEqual(decisions, [(1.2, "below_min_shot_duration"), (1.8, None)])

    def test_missing_final_frame_duration_is_not_inferred_from_another_track(self):
        end = runpy.run_path(str(PROBE))["video_end"]
        self.assertEqual(end(0, 1.96, None, None, 2.0, "1/25", single_stream=True),
                         (2.0, "container_fallback"))
        with self.assertRaisesRegex(ValueError, "cannot verify video end"):
            end(1.0, 2.96, None, None, 6.0, "1/1000", single_stream=False)
        with self.assertRaisesRegex(ValueError, "cannot verify video end"):
            end(0.0, 1.96, None, None, 6.0, "1/1000", single_stream=False)
        with self.assertRaisesRegex(ValueError, "exceeds container"):
            end(1.0, 2.96, None, 3.1, 3.0, "1/1000", single_stream=False)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class ProbeTimebase(unittest.TestCase):
    def test_raw_frames_without_duration_evidence_do_not_replace_existing_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "timecode-less.mjpg"
            subprocess.run([
                "ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                "color=black:s=160x90:r=24:d=4",
                "-vf", "drawbox=color=white:t=fill:enable='gte(n,84)'",
                "-c:v", "mjpeg", "-threads:v", "1", "-f", "mjpeg", str(video),
            ], check=True)
            out = root / "existing"
            out.mkdir()
            manifest = out / "video_manifest.json"
            manifest.write_bytes(b'{"retained": true}\n')
            for dest in (root / "new", out):
                with self.subTest(existing=dest == out):
                    result = subprocess.run([
                        sys.executable, str(PROBE), str(video), "--output-dir", str(dest), "--overwrite",
                    ], capture_output=True, text=True, encoding="utf-8")
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("could not determine a positive duration", result.stderr)
                    self.assertFalse((root / "new").exists())
                    self.assertEqual(list(out.iterdir()), [manifest])
                    self.assertEqual(manifest.read_bytes(), b'{"retained": true}\n')

    def test_audio_preroll_does_not_shorten_picture_or_pad_it_to_audio_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for delay, origin in ((1, 0), (1, 5), (0, 0)):
                with self.subTest(delay=delay, origin=origin):
                    out = root / f"probe-{delay}-{origin}"
                    video = out.with_suffix(".mov")
                    subprocess.run([
                        "ffmpeg", "-v", "error", "-nostdin", "-itsoffset", str(delay),
                        "-f", "lavfi", "-i", "color=black:s=160x90:r=25:d=2",
                        "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=16000:duration=3",
                        "-vf", "drawbox=color=white:t=fill:enable='gte(n,30)'",
                        "-c:v", "mpeg4", "-threads:v", "1", "-c:a", "pcm_s16le",
                        "-output_ts_offset", str(origin), str(video),
                    ], check=True)
                    result = subprocess.run([
                        sys.executable, str(PROBE), str(video), "--extract-audio", "--output-dir", str(out),
                    ], capture_output=True, text=True, encoding="utf-8")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    record = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
                    self.assertEqual(record["sampling"]["scene_timestamps"], [delay + 1.2])
                    first, last = record["shot_intervals"]
                    self.assertEqual((first["start"], first["end"]), (delay, delay + 1.2))
                    self.assertEqual((last["start"], last["end"]), (delay + 1.2, delay + 2))
                    self.assertEqual(last["ending_timestamp"], delay + 1.96)
                    pixel = subprocess.check_output([
                        "ffmpeg", "-v", "error", "-nostdin", "-i", last["ending_frame"],
                        "-vf", "scale=1:1,format=gray", "-f", "rawvideo", "-",
                    ])
                    self.assertGreater(pixel[0], 220)
                    with wave.open(record["audio"]["path"], "rb") as audio:
                        self.assertEqual(audio.getnframes(), 3 * 16000)
                    source = record["source"]
                    self.assertEqual(source["duration_seconds"], delay + 2)
                    self.assertEqual(source["video_start_seconds"], delay)
                    self.assertEqual(source["video_duration_seconds"], 2)

    def test_wav_zero_maps_to_shot_clock_not_necessarily_first_picture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for delay, origin, gap in ((0.6, 0, False), (0, 0, False), (0.6, 5, False), (0, 0, True)):
                with self.subTest(delay=delay, origin=origin, gap=gap):
                    out = root / f"clip-{int(delay * 10)}-{origin}-{int(gap)}"
                    video = out.with_suffix(".mp4" if gap else ".mov")
                    audio = (["-af", "aselect='not(between(t,0.3,0.8))'", "-c:a", "aac"]
                             if gap else ["-c:a", "pcm_s16le"])
                    subprocess.run([
                        "ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", "color=black:s=160x90:r=25:d=2",
                        "-itsoffset", str(delay), "-f", "lavfi", "-i", "sine=frequency=400:sample_rate=16000:duration=1.2",
                        "-vf", "drawbox=color=white:t=fill:enable='gte(n,15)'", "-c:v", "mpeg4", "-threads:v", "1",
                        *audio, "-output_ts_offset", str(origin), str(video),
                    ], check=True)
                    decoded = json.loads(subprocess.check_output([
                        "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_frames", "-show_entries",
                        "frame=pts,nb_samples:stream=time_base:format=start_time", "-of", "json", str(video),
                    ]))
                    self.assertEqual(decoded["streams"][0]["time_base"], "1/16000")
                    self.assertAlmostEqual(float(decoded["format"]["start_time"]), origin)
                    frames = decoded["frames"]
                    self.assertEqual(frames[0]["pts"], round(16000 * (origin + delay)))
                    self.assertEqual(any(a["pts"] + a["nb_samples"] != b["pts"]
                                         for a, b in zip(frames, frames[1:])), gap)
                    old = root / "plain.wav"
                    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(video),
                                    "-vn", "-ac", "1", "-ar", "16000", str(old)], check=True)
                    subprocess.run([sys.executable, str(PROBE), str(video), "--extract-audio", "--output-dir", str(out)],
                                   check=True, capture_output=True)
                    record = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
                    self.assertEqual(record["shot_intervals"][1]["start"], 0.6)
                    wav = record["audio"]
                    self.assertEqual(Path(wav["path"]).read_bytes(), old.read_bytes())
                    with wave.open(wav["path"], "rb") as handle:
                        self.assertEqual(handle.getnframes(), sum(f["nb_samples"] for f in frames))
                    self.assertEqual(wav["timeline_start_seconds"], None if gap else delay)

    def test_choose_the_cue_track_by_absolute_stream_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "cues.mov"
            # Audio 0 before the cut, video 1, default audio 2 after the cut.
            subprocess.run([
                "ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", "color=black:s=160x90:r=25:d=1.5",
                "-f", "lavfi", "-i", "sine=frequency=350:sample_rate=48000:duration=1.5",
                "-itsoffset", "0.75", "-f", "lavfi", "-i", "sine=frequency=800:sample_rate=48000:duration=0.75",
                "-map", "1:a", "-map", "0:v", "-map", "2:a", "-vf", "drawbox=color=white:t=fill:enable='gte(n,15)'",
                "-filter:a:0", "aeval='if(between(t,0.2,0.3),val(0),0)'",
                "-c:v", "mpeg4", "-threads:v", "1", "-c:a", "pcm_s16le",
                "-disposition:a:0", "0", "-disposition:a:1", "default", "-output_ts_offset", "3", str(video),
            ], check=True)
            for index, delay in ((None, None), (0, 0.0), (2, 0.75)):
                with self.subTest(index=index):
                    out = root / str(index)
                    selection = [] if index is None else ["--audio-stream-index", str(index)]
                    mapping = [] if index is None else ["-map", f"0:{index}"]
                    control = root / f"control-{index}.wav"
                    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(video), "-vn", *mapping,
                                    "-ac", "1", "-ar", "16000", str(control)], check=True)
                    subprocess.run([sys.executable, str(PROBE), str(video), "--extract-audio", *selection,
                                    "--output-dir", str(out)], check=True, capture_output=True)
                    record = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
                    self.assertEqual(record["sampling"]["scene_timestamps"], [0.6])
                    audio = record["audio"]
                    self.assertEqual(audio.get("source_stream_index"), index)
                    self.assertEqual(audio["timeline_start_seconds"], delay)
                    self.assertEqual(Path(audio["path"]).read_bytes(), control.read_bytes())
            self.assertNotEqual((root / "control-0.wav").read_bytes(), (root / "control-2.wav").read_bytes())

            previous = root / "2"
            snapshot = {f: f.read_bytes() for f in previous.rglob("*") if f.is_file()}
            for index, flags in ((0, []), (1, ["--extract-audio"]), (3, ["--extract-audio"]),
                                 (2, ["--extract-audio", "--audio-stream-index", "0"])):
                with self.subTest(invalid=index):
                    result = subprocess.run([sys.executable, str(PROBE), str(video), *flags, "--audio-stream-index",
                                             str(index), "--output-dir", str(previous), "--overwrite"],
                                            capture_output=True, text=True, encoding="utf-8")
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("--audio-stream-index", result.stderr)
                    self.assertEqual({f: f.read_bytes() for f in previous.rglob("*") if f.is_file()}, snapshot)

    def test_missing_track_duration_uses_decoded_endpoint_not_audio_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for delay in (0, 1):
                with self.subTest(delay=delay):
                    video, out = root / f"clip-{delay}.mkv", root / f"probe-{delay}"
                    subprocess.run([
                        "ffmpeg", "-v", "error", "-nostdin", "-itsoffset", str(delay),
                        "-f", "lavfi", "-i", "color=black:s=160x90:r=25:d=2",
                        "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=16000:duration=6",
                        "-vf", "drawbox=color=white:t=fill:enable='gte(n,30)'",
                        "-c:v", "mpeg4", "-threads:v", "1", "-c:a", "pcm_s16le", str(video),
                    ], check=True)
                    metadata = json.loads(subprocess.check_output([
                        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=duration:format=duration", "-of", "json", str(video),
                    ]))
                    self.assertIn(metadata["streams"][0].get("duration"), (None, "N/A"))
                    self.assertEqual(float(metadata["format"]["duration"]), 6)
                    # Some FFmpeg builds omit frame duration in showinfo. The
                    # observable behavior there must be a hold, not a guess.
                    trace = subprocess.run([
                        "ffmpeg", "-hide_banner", "-nostdin", "-i", str(video), "-map", "0:v:0", "-an",
                        "-vf", "showinfo=checksum=0", "-f", "null", "-",
                    ], check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
                    tails = [line for line in trace.stderr.splitlines() if "pts_time:" in line and "showinfo" in line]
                    self.assertEqual(len(tails), 50)
                    result = subprocess.run([
                        sys.executable, str(PROBE), str(video), "--extract-audio", "--output-dir", str(out),
                    ], capture_output=True, text=True, encoding="utf-8")
                    if not re.search(r"\bduration_time:\s*0\.04\b", tails[-1]):
                        self.assertEqual(result.returncode, 1)
                        self.assertIn("cannot verify video end", result.stderr)
                        self.assertFalse(out.exists())
                        continue
                    self.assertEqual(result.returncode, 0, result.stderr)
                    record = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
                    self.assertEqual(record["source"]["duration_basis"], "decoded_final_frame")
                    self.assertEqual(record["source"]["duration_seconds"], delay + 2)
                    self.assertIsNone(record["source"]["video_duration_seconds"])
                    tail = record["shot_intervals"][-1]
                    self.assertEqual((tail["start"], tail["end"], tail["ending_timestamp"]),
                                     (delay + 1.2, delay + 2, delay + 1.96))
                    with wave.open(record["audio"]["path"], "rb") as audio:
                        self.assertEqual(audio.getnframes(), 6 * 16000)
