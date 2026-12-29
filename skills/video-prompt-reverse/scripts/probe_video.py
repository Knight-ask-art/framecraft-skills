#!/usr/bin/env python3
"""Probe a video, extract deterministic analysis frames, and optionally build timestamped contact sheets."""

from __future__ import annotations

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import wave
from bisect import bisect_left
from collections import deque
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from queue import SimpleQueue
from statistics import median
from threading import Thread
from typing import BinaryIO, Iterable, Iterator


PTS_RE = re.compile(r"\bpts:\s*(-?\d+)\s+pts_time:\s*(-?[\d.]+(?:e[+-]?\d+)?)", re.I)
TIME_BASE_RE = re.compile(r"config in time_base:\s*(\d+)/(\d+)")
FRAME_DURATION_RE = re.compile(r"\bduration:\s*(\d+)\s+duration_time:")
FRAME_GEOMETRY_RE = re.compile(r"\bsar:\s*(\d+)/(\d+)\s+s:\s*(\d+)x(\d+)\b")
MAX_FLASH_SECONDS = 0.28
MOTION_WINDOW_SECONDS = 0.14
SCENE_SCORE_RE = re.compile(r"lavfi\.scene_score=([0-9]+(?:\.[0-9]+)?)")
MAFD_RE = re.compile(r"lavfi\.scd\.mafd=([0-9]+(?:\.[0-9]+)?)")
THUMB_W = 24
THUMB_H = 14
THUMB_BYTES = THUMB_W * THUMB_H * 3


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(command: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=check,
    )


def parse_rate(value: str | None) -> float | None:
    if not value or value in {"0/0", "N/A"}:
        return None
    if "/" in value:
        numerator, denominator = value.split("/", 1)
        if float(denominator) == 0:
            return None
        return float(numerator) / float(denominator)
    return float(value)


QUARTER_TURNS = {
    90: "00000000: 0 -65536 0 00000001: 65536 0 0 00000002: 0 0 1073741824".split(),
    -90: "00000000: 0 65536 0 00000001: -65536 0 0 00000002: 0 0 1073741824".split(),
    180: "00000000: -65536 0 0 00000001: 0 -65536 0 00000002: 0 0 1073741824".split(),
    -180: "00000000: -65536 0 0 00000001: 0 -65536 0 00000002: 0 0 1073741824".split(),
}


def stream_rotation_ccw(video: dict, fmt: dict) -> int | None:
    """Verify one exact quarter-turn display matrix, rejecting tags or another transform."""
    if any(key.lower() in ("rotate", "rotation")
           for item in (video, fmt) for key in (item.get("tags") or {})):
        return None
    sides = video.get("side_data_list") or []
    matrices = [side for side in sides if side.get("side_data_type") == "Display Matrix"]
    if not matrices:
        return 0
    if len(matrices) != 1 or len(sides) != 1:
        return None
    side = matrices[0]
    angle = side.get("rotation")
    if (type(angle) in (int, float) and not isinstance(angle, bool)
            and angle in QUARTER_TURNS
            and str(side.get("displaymatrix", "")).replace("\\n", " ").split() == QUARTER_TURNS[angle]):
        return int(angle)
    return None


def display_geometry(
    source: dict, sar: str, rotation_ccw: int = 0,
) -> tuple[dict, tuple[int, int]]:
    """Exact display geometry for unrotated anamorphic or verified quarter-turn sources."""
    width, height = source.get("width"), source.get("height")
    if (not isinstance(sar, str) or not re.fullmatch(r"[1-9][0-9]{0,9}:[1-9][0-9]{0,9}", sar)
            or any(type(v) is not int or v <= 0 for v in (width, height))
            or "video_start_seconds" not in source):
        raise ValueError("incomplete display geometry; re-probe the source")
    if type(rotation_ccw) is not int or rotation_ccw not in (0, 90, -90, 180, -180):
        raise ValueError("unsupported display rotation geometry; re-probe the source")
    sample = Fraction(*map(int, sar.split(":")))
    if sample == 1:
        if rotation_ccw == 0:
            raise ValueError("cannot confirm display geometry without a verified rotation")
        display_width, display_height = (
            (height, width) if rotation_ccw in (90, -90) else (width, height)
        )
        divisor = math.gcd(display_width, display_height)
        x, y = display_width // divisor, display_height // divisor
        factor = min(1280 // x, 2560 // y) // 2 * 2
        if not factor:
            raise ValueError("cannot confirm rotated geometry at this preview size")
        basis = [source["sha256"], width, height, source["video_start_seconds"],
                 source["duration_seconds"], sar, rotation_ccw]
        record = {
            "sample_aspect_ratio": sar, "rotation_ccw": rotation_ccw,
            "display_aspect_ratio": f"{x}:{y}",
            "basis_sha256": hashlib.sha256(json.dumps(basis).encode()).hexdigest(),
        }
        return record, (x * factor, y * factor)
    if rotation_ccw != 0:
        raise ValueError("cannot verify anamorphic geometry with a display transform")
    ratio = Fraction(width, height) * sample
    x, y = ratio.numerator, ratio.denominator
    # Fit even JPEG dimensions without clipping the edges or rounding the aspect.
    factor = min(1280 // x, 2560 // y) // 2 * 2
    if not factor:
        raise ValueError("cannot confirm anamorphic geometry at this preview size")
    basis = [source["sha256"], width, height, source["video_start_seconds"], source["duration_seconds"], sar]
    record = {"sample_aspect_ratio": sar, "display_aspect_ratio": f"{x}:{y}",
              "basis_sha256": hashlib.sha256(json.dumps(basis).encode()).hexdigest()}
    return record, (x * factor, y * factor)


def _frame_display_matrices(side: list[str]) -> list[tuple[list[str], int]] | None:
    matrices = []
    index = 0
    while index < len(side):
        item = side[index]
        if item.lower() in {"display matrix", "3x3 displaymatrix"}:
            if index + 2 >= len(side):
                return None
            matrix = side[index + 1].replace("\\n", " ").split()
            try:
                angle = int(side[index + 2])
            except ValueError:
                return None
            matrices.append((matrix, angle))
            index += 3
        else:
            index += 1
    return matrices


def frame_rotation_matches(side: list[str], expected_rotation: int) -> bool:
    matrices = _frame_display_matrices(side)
    if matrices is None:
        return False
    if expected_rotation == 0:
        return not matrices
    if len(matrices) != 1:
        return False
    matrix, angle = matrices[0]
    if matrix != QUARTER_TURNS[expected_rotation]:
        return False
    return angle == expected_rotation or (
        angle in (180, -180) and expected_rotation in (180, -180)
    )


def verify_frame_geometry(
    ffprobe: str, video: Path, stream: dict, frame_count: int, expected_rotation: int = 0,
) -> None:
    """A filter graph can pin SAR to its first input. Check every decoded frame independently."""
    geometry = [str(stream["width"]), str(stream["height"]), stream["sample_aspect_ratio"]]
    anamorphic = stream["sample_aspect_ratio"] != "1:1"
    fields = "frame=width,height,sample_aspect_ratio:frame_side_data=side_data_type,displaymatrix,rotation"
    command = [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", fields,
               "-of", "compact=p=0:nk=1", str(video)]
    count = 0
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace") as process:
        assert process.stdout is not None
        try:
            for raw in process.stdout:
                line = raw.rstrip("\r\n")
                if not line:
                    continue
                parts = line.split("|")
                if parts[:3] != geometry:
                    raise ValueError(
                        f"unknown or changing frame geometry at decoded frame {count + 1}; "
                        "check or split the clip"
                    )
                side = [item for item in parts[3:]
                        if item != "H.26[45] User Data Unregistered SEI message"]
                if not frame_rotation_matches(side, expected_rotation):
                    if anamorphic and side:
                        raise ValueError("cannot verify anamorphic frame geometry with a display transform")
                    raise ValueError(
                        f"changing or unverified frame geometry at decoded frame {count + 1}; "
                        "check or split the clip"
                    )
                count += 1
            if process.wait() or count != frame_count:
                raise ValueError("incomplete frame geometry scan; check the whole clip")
        finally:
            if process.poll() is None:
                process.kill()


def iter_scene_metadata(lines: Iterable[str]) -> Iterator[dict]:
    """Read decoder PTS and frame-change measurements from FFmpeg logs."""
    current = None
    for line in lines:
        pts_match = PTS_RE.search(line)
        if pts_match:
            if current is not None:
                yield current
            current = {
                "pts": int(pts_match.group(1)), "timestamp": float(pts_match.group(2)), "scene_score": None,
            }
        elif current is not None:
            if score := SCENE_SCORE_RE.search(line):
                current["scene_score"] = float(score.group(1))
            elif mafd := MAFD_RE.search(line):
                current["mafd"] = float(mafd.group(1))
    if current is not None:
        yield current


def parse_scene_metadata(text: str) -> list[dict]:
    candidates = {item["pts"]: item for item in iter_scene_metadata(text.splitlines())}
    return [candidates[pts] for pts in sorted(candidates)]


def candidates_from_measurements(lines: Iterable[str], threshold: float) -> list[dict]:
    """Supplement scene scores when two adjacent changes form an isolated pair."""
    window: deque[dict] = deque(maxlen=4)
    candidates: dict[int, dict] = {}
    for frame in iter_scene_metadata(lines):
        window.append(frame)
        if (frame["scene_score"] or 0) > threshold:
            candidates[frame["pts"]] = frame
        if len(window) == window.maxlen:
            previous, first, second, following = window
            first_change, second_change = first.get("mafd", 0), second.get("mafd", 0)
            # The scene score discounts changes close in size to the preceding
            # change. MAFD lets us recover a visually strong adjacent cut when
            # both sides of the pair are settled.
            if ((first["scene_score"] or 0) > threshold >= (second["scene_score"] or 0)
                    and first_change > 0 and second_change >= 0.85 * first_change
                    and max(previous.get("mafd", 0), following.get("mafd", 0)) < 0.5 * first_change):
                candidates[second["pts"]] = {**second, "candidate_source": "adjacent_frame_change"}
    return [candidates[pts] for pts in sorted(candidates)]


def detect_scene_candidates(
    ffmpeg: str, video: Path, scene_threshold: float, *, raw_only: bool,
) -> list[dict]:
    command = [ffmpeg, "-hide_banner", "-nostdin", "-nostats", "-i", str(video), "-map", "0:v:0", "-an"]
    if not raw_only and scene_threshold < 1:
        measurements = "scdet,select=gte(scene\\,0),metadata=mode=print:file=-"
        with subprocess.Popen(
            [*command, "-vf", measurements, "-f", "null", "-"], stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
        ) as process:
            assert process.stdout is not None
            candidates = candidates_from_measurements(process.stdout, scene_threshold)
            if process.wait() == 0:
                return candidates

    selection = f"select=gt(scene\\,{scene_threshold})"
    result = run([*command, "-vf", f"{selection},metadata=mode=print:file=-", "-f", "null", "-"], check=False)
    if result.returncode == 0:
        return parse_scene_metadata(result.stdout)

    result = run([*command, "-vf", f"{selection},showinfo", "-f", "null", "-"])
    return parse_scene_metadata(result.stderr)


def scan_video_frames(
    ffmpeg: str, video: Path, candidates: list[dict], thumbnail_file: BinaryIO,
    *, retain_context: bool, stream: dict,
) -> tuple[list[float], dict[int, int], dict[int, int], float | None]:
    """Pair thumbnails with PTS and return the last decoded frame's end if exposed."""
    sar = stream["sample_aspect_ratio"]
    anamorphic = sar != "1:1"
    expected = (*sar.split(":"), str(stream["width"]), str(stream["height"]))
    conflict = False
    # Observe decoded samples before the thumbnail scale rewrites their SAR.
    rotate_flags = ["-noautorotate"] if anamorphic else []
    command = [
        ffmpeg, "-hide_banner", "-nostdin", "-nostats", *rotate_flags, "-i", str(video), "-map", "0:v:0", "-an",
        "-vf", f"showinfo=checksum=0,scale={THUMB_W}:{THUMB_H}:flags=area,format=rgb24",
        "-fps_mode", "passthrough", "-threads:v", "1", "-f", "rawvideo", "-",
    ]
    candidate_times = sorted(item["timestamp"] for item in candidates) if retain_context else []
    candidate_pts = {item["pts"] for item in candidates}
    context_radius = MAX_FLASH_SECONDS + MOTION_WINDOW_SECONDS + 0.04
    stamps: SimpleQueue = SimpleQueue()
    diagnostics: deque[str] = deque(maxlen=8)
    timestamps: list[float] = []
    candidate_frames: dict[int, int] = {}
    offsets: dict[int, int] = {}
    terminal_end = None

    def read_pts(stderr: BinaryIO) -> None:
        nonlocal conflict
        numerator, denominator = 0, 1
        try:
            for raw_line in stderr:
                line = raw_line.decode("utf-8", errors="replace")
                if "Parsed_showinfo" in line:
                    if anamorphic and "displaymatrix" in line.lower().replace(" ", ""):
                        conflict = True
                    if base := TIME_BASE_RE.search(line):
                        numerator, denominator = int(base.group(1)), int(base.group(2))
                    elif match := PTS_RE.search(line):
                        geometry = FRAME_GEOMETRY_RE.search(line)
                        if not geometry or geometry.groups()[:2] != expected[:2] or (
                                anamorphic and geometry.groups() != expected):
                            conflict = True
                        pts = int(match.group(1))
                        timestamp = pts * numerator / denominator if numerator else float(match.group(2))
                        duration = FRAME_DURATION_RE.search(line)
                        ticks = int(duration.group(1)) if duration is not None else 0
                        end = (pts + ticks) * numerator / denominator if numerator and ticks > 0 else None
                        stamps.put((pts, timestamp, end))
                elif line.strip():
                    diagnostics.append(line.strip())
        finally:
            stamps.put(None)

    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        assert process.stdout is not None and process.stderr is not None
        reader = Thread(target=read_pts, args=(process.stderr,))
        reader.start()
        try:
            while rgb := process.stdout.read(THUMB_BYTES):
                stamp = stamps.get()
                if len(rgb) != THUMB_BYTES or stamp is None:
                    raise RuntimeError("FFmpeg returned a thumbnail without a matching frame timestamp")
                pts, timestamp, terminal_end = stamp
                index = len(timestamps)
                timestamps.append(timestamp)
                if pts in candidate_pts:
                    candidate_frames[pts] = index
                next_candidate = bisect_left(candidate_times, timestamp - context_radius)
                if next_candidate < len(candidate_times) and candidate_times[next_candidate] <= timestamp + context_radius:
                    offsets[index] = thumbnail_file.tell()
                    thumbnail_file.write(rgb)
            if process.wait() != 0:
                raise RuntimeError(f"FFmpeg frame scan failed: {' '.join(diagnostics)}")
            if stamps.get() is not None:
                raise RuntimeError("FFmpeg returned a timestamp without a matching thumbnail")
        finally:
            if process.poll() is None:
                process.kill()
            reader.join()
    if conflict:
        raise ValueError("cannot verify constant sample geometry; check rotation, pixel aspect or mixed sources")
    if not timestamps or any(right < left for left, right in zip(timestamps, timestamps[1:])):
        raise RuntimeError("Video has no usable display-order frame timeline")
    return timestamps, candidate_frames, offsets, terminal_end


def frame_luma_stats(rgb: bytes) -> dict | None:
    """Compute Rec.601 luma array and exposure/clipping statistics for a THUMB_W x THUMB_H RGB24 thumbnail."""
    expected_pixels = THUMB_W * THUMB_H
    if len(rgb) < expected_pixels * 3:
        return None
    luma = [0.0] * expected_pixels
    total = 0.0
    high_clipped = 0
    low_clipped = 0
    for i in range(expected_pixels):
        o = i * 3
        val = 0.299 * rgb[o] + 0.587 * rgb[o + 1] + 0.114 * rgb[o + 2]
        luma[i] = val
        total += val
        if val >= 235.0:
            high_clipped += 1
        elif val <= 18.0:
            low_clipped += 1
    mean = total / expected_pixels
    var = sum((v - mean) ** 2 for v in luma) / expected_pixels
    return {
        "luma": luma,
        "mean": mean,
        "std": math.sqrt(var),
        "high_clip_ratio": high_clipped / expected_pixels,
        "low_clip_ratio": low_clipped / expected_pixels,
    }


def _zncc_overlap(
    ya: list[float],
    yb: list[float],
    width: int,
    height: int,
    dx: int,
    dy: int,
    min_std_a: float,
    min_std_b: float,
) -> float | None:
    """Compute ZNCC over the overlapping rectangle for camera displacement (dx, dy)."""
    ow = width - abs(dx)
    oh = height - abs(dy)
    if ow < max(8, int(width * 0.58)) or oh < max(6, int(height * 0.60)):
        return None
    ax0 = dx if dx > 0 else 0
    bx0 = -dx if dx < 0 else 0
    ay0 = dy if dy > 0 else 0
    by0 = -dy if dy < 0 else 0
    count = ow * oh

    sum_a = 0.0
    sum_b = 0.0
    for r in range(oh):
        ra = (ay0 + r) * width + ax0
        rb = (by0 + r) * width + bx0
        for c in range(ow):
            sum_a += ya[ra + c]
            sum_b += yb[rb + c]
    mean_a = sum_a / count
    mean_b = sum_b / count

    var_a = 0.0
    var_b = 0.0
    cov = 0.0
    for r in range(oh):
        ra = (ay0 + r) * width + ax0
        rb = (by0 + r) * width + bx0
        for c in range(ow):
            da = ya[ra + c] - mean_a
            db = yb[rb + c] - mean_b
            var_a += da * da
            var_b += db * db
            cov += da * db

    std_a = math.sqrt(var_a / count)
    std_b = math.sqrt(var_b / count)
    if std_a < min_std_a or std_b < min_std_b:
        return None
    zncc = cov / (math.sqrt(var_a * var_b) or 1e-9)
    return max(-1.0, min(1.0, zncc))


def frame_structural_similarity(rgb_a: bytes, rgb_b: bytes) -> tuple[float, str]:
    """
    Compute luminance-invariant structural similarity between two equal-sized RGB24 thumbnails.

    - For textured frames (std_Y >= 6.0): returns Zero-Mean Normalized Cross-Correlation (ZNCC)
      on Rec.601 luma.
    - For flat/low-variance frames (e.g., solid-color title cards or synthetic color clips):
      falls back to raw RGB similarity so distinct flat colors (e.g., red -> blue) are NOT merged.
    """
    if len(rgb_a) != len(rgb_b) or len(rgb_a) < 3 or len(rgb_a) % 3 != 0:
        return 0.0, "invalid"

    n = len(rgb_a) // 3
    ya = [0.0] * n
    yb = [0.0] * n
    sum_a = 0.0
    sum_b = 0.0
    for i in range(n):
        o = i * 3
        la = 0.299 * rgb_a[o] + 0.587 * rgb_a[o + 1] + 0.114 * rgb_a[o + 2]
        lb = 0.299 * rgb_b[o] + 0.587 * rgb_b[o + 1] + 0.114 * rgb_b[o + 2]
        ya[i] = la
        yb[i] = lb
        sum_a += la
        sum_b += lb

    mean_a = sum_a / n
    mean_b = sum_b / n
    var_a = 0.0
    var_b = 0.0
    cov = 0.0
    for i in range(n):
        da = ya[i] - mean_a
        db = yb[i] - mean_b
        var_a += da * da
        var_b += db * db
        cov += da * db

    std_a = math.sqrt(var_a / n)
    std_b = math.sqrt(var_b / n)

    if std_a >= 6.0 and std_b >= 6.0:
        return max(-1.0, min(1.0, cov / math.sqrt(var_a * var_b))), "zncc_luma"

    # Flat or near-uniform frames: compare direct RGB similarity so solid color cuts survive
    abs_diff = sum(abs(rgb_a[i] - rgb_b[i]) for i in range(len(rgb_a))) / len(rgb_a)
    rgb_sim = 1.0 - (abs_diff / 255.0)
    return max(0.0, min(1.0, rgb_sim)), "flat_rgb"


def exposure_direction(anchor: bytes, changed: bytes) -> int:
    """Return the direction of a broad exposure change, or 0 for other image changes."""
    pixels = len(anchor) // 3
    for direction in (1, -1):
        moving = opposed = 0
        for index in range(0, len(anchor), 3):
            delta = sum(changed[index + channel] - anchor[index + channel] for channel in range(3))
            moving += direction * delta >= 54
            opposed += direction * delta <= -36
        if moving >= 0.63 * pixels and opposed <= 0.13 * pixels:
            return direction
    return 0


def is_washout(stats: dict, direction: int) -> bool:
    """A clipped exposure has lost almost all spatial detail in the thumbnail."""
    if direction == 1:
        return stats["high_clip_ratio"] >= 0.65 and stats["std"] <= 20 and min(stats["luma"]) >= 160
    return stats["low_clip_ratio"] >= 0.65 and stats["std"] <= 14 and max(stats["luma"]) <= 85


def exposure_step(before: bytes, after: bytes) -> bool:
    """Find a broad per-channel change with a consistent direction within that channel."""
    pixels = len(before) // 3
    changed_channels = 0
    for channel in range(3):
        deltas = [after[i] - before[i] for i in range(channel, len(before), 3)]
        for sign in (1, -1):
            if (sum(sign * value >= 14 for value in deltas) >= 0.70 * pixels
                    and sum(sign * value <= -10 for value in deltas) <= 0.10 * pixels):
                changed_channels += 1
                break
    return changed_channels >= 2 or exposure_direction(before, after) != 0


def correlation_at_shift(left: dict, right: dict, dx: int, dy: int) -> float:
    result = _zncc_overlap(
        left["luma"], right["luma"], THUMB_W, THUMB_H, dx, dy,
        max(6, 0.45 * left["std"]), max(6, 0.45 * right["std"]),
    )
    return result if result is not None else -1.0


def observed_motion(left: dict, right: dict, dt: float) -> tuple[float, float] | None:
    if dt <= 0:
        return None
    direct = correlation_at_shift(left, right, 0, 0)
    best, best_dx, best_dy = direct, 0, 0
    for dy in range(-2, 3):
        for dx in range(-4, 5):
            score = correlation_at_shift(left, right, dx, dy)
            if score > best + 0.012:
                best, best_dx, best_dy = score, dx, dy
    if best < 0.88:
        return None
    return best_dx / dt, best_dy / dt


def motion_across(
    left: int, right: int, lower: int, upper: int, timestamps: list[float], sample,
) -> tuple[float, float]:
    left_time = timestamps[left]
    right_time = timestamps[right]
    pre = max(lower, bisect_left(timestamps, left_time - MOTION_WINDOW_SECONDS))
    post = min(upper, bisect_left(timestamps, right_time + MOTION_WINDOW_SECONDS) - 1)
    pre_frame = sample(pre)
    post_frame = sample(post)
    if pre_frame is None or post_frame is None:
        return 0.0, 0.0
    left_motion = observed_motion(pre_frame[1], sample(left)[1], left_time - timestamps[pre])
    right_motion = observed_motion(sample(right)[1], post_frame[1], timestamps[post] - right_time)
    if left_motion is None or right_motion is None:
        return 0.0, 0.0

    distance = right_time - left_time
    x1, y1 = (component * distance for component in left_motion)
    x2, y2 = (component * distance for component in right_motion)
    if abs(x1 - x2) > 2.5 or abs(y1 - y2) > 1.5:
        return 0.0, 0.0
    return (left_motion[0] + right_motion[0]) / 2, (left_motion[1] + right_motion[1]) / 2


def compare_frames(
    left: tuple[bytes, dict], right: tuple[bytes, dict], motion: tuple[float, float], dt: float,
) -> tuple[float, str]:
    score, metric = frame_structural_similarity(left[0], right[0])
    dx, dy = (round(component * dt) for component in motion)
    if metric == "flat_rgb" or dx == dy == 0:
        return score, metric
    shifts = [
        (x, y) for x in range(dx - 1, dx + 2) for y in range(dy - 1, dy + 2)
        if abs(x) <= 8 and abs(y) <= 4
    ]
    aligned = max((correlation_at_shift(left[1], right[1], x, y) for x, y in shifts), default=-1.0)
    if aligned > score:
        return aligned, "motion_aligned_zncc"
    return score, metric


def timing_seconds(value: str | None) -> float | None:
    if value in (None, "", "N/A"):
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("non-finite video timing metadata")
    return result


def video_end(
    start: float, last_pts: float, track_length: float | None, terminal_end: float | None,
    container_length: float | None, time_base: str | None, *, single_stream: bool,
) -> tuple[float, str]:
    if track_length is not None:
        end, basis = start + track_length, "video_start_plus_duration"
    elif terminal_end is not None:
        # Metadata is quoted to microseconds and a muxer may round a display
        # interval to a track tick. Reject larger contradictions, not rounding.
        tolerance = 0.000002 + (parse_rate(time_base) or 0)
        if container_length is not None and terminal_end > container_length + tolerance:
            raise ValueError("decoded final frame exceeds container duration; check video endpoint")
        end, basis = terminal_end, "decoded_final_frame"
    elif start == 0 and single_stream and container_length is not None:
        # Legacy FFmpeg may not expose frame duration. Only a single
        # undelayed video can use the container as a labeled fallback.
        end, basis = container_length, "container_fallback"
    else:
        raise ValueError("cannot verify video end from the track or final frame; container may include audio or subtitle tails")
    if end <= last_pts:
        raise ValueError("cannot verify a video timeline covering the final decoded frame")
    return end, basis


def verify_video_start(stream: dict, container: dict, start: float) -> None:
    """Check the first decoded picture against FFmpeg's input-relative clock."""
    # FFmpeg usually subtracts format.start_time, but some demuxers rebase the
    # selected stream alone. Don't silently shift picture against the audio.
    stream_start = timing_seconds(stream.get("start_time"))
    origin = timing_seconds(container.get("start_time"))
    if stream_start is None or origin is None:
        if start != 0:
            raise ValueError("cannot verify delayed video start on the source timeline")
    else:
        # ffprobe prints microseconds; FFmpeg rounds the origin to a stream tick.
        tolerance = 0.000002 + (parse_rate(stream.get("time_base")) or 0) / 2
        if start < 0 or abs(start - (stream_start - origin)) > tolerance:
            raise ValueError("decoded video start conflicts with the source timeline; check A/V offsets")


AUDIO_FRAME = re.compile(
    r"^\[ashowinfo@(src|wav) [^]]+\]\s+n:\s*(\d+)\s+pts:\s*(-?\d+)\s+.*?"
    r"\brate:\s*(\d+)\s+nb_samples:\s*(\d+)\b"
)


def extract_audio(ffmpeg: str, video: Path, wav: Path, streams: list[dict], container: dict,
                  video_stream: dict, *, selected: dict | None = None) -> dict:
    """WAV has no input PTS. Map sample zero to the shot clock only on a continuous decode."""
    # Preserve automatic extraction unless the caller has identified an exact
    # input stream. Only that stream can then supply our timing evidence.
    mapping = []
    if selected is not None:
        mapping = ["-map", f"0:{selected['index']}"]
        streams = [selected]
    # Observe both sides of the normal mono conversion, in their own sample ticks.
    filters = ("asettb=1/sr,ashowinfo@src,aformat=sample_fmts=s16:sample_rates=16000:"
               "channel_layouts=mono,asettb=1/16000,ashowinfo@wav")
    command = [ffmpeg, "-hide_banner", "-loglevel", "info", "-nostats", "-nostdin", "-y",
               "-i", str(video), "-vn", *mapping, "-af", filters, "-ac", "1", "-ar", "16000", str(wav)]
    continuous = len(streams) == 1 and timing_seconds(video_stream.get("start_time")) is not None
    # Track counts as we drain stderr; do not keep an entire clip's worth of logs.
    first = {}
    counts = {"src": 0, "wav": 0}
    blocks = {"src": 0, "wav": 0}
    tail = deque(maxlen=8)
    with subprocess.Popen(command, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace") as proc:
        assert proc.stderr is not None
        for line in proc.stderr:
            if not line.startswith("[ashowinfo@"):
                tail.append(line)
                continue
            match = AUDIO_FRAME.match(line)
            if not match:
                continuous = False
                continue
            side = match[1]
            index, pts, rate, size = map(int, match.groups()[1:])
            start, hz = first.setdefault(side, (pts, rate))
            if (index != blocks[side] or pts != start + counts[side] or hz != rate
                    or size <= 0 or rate <= 0 or start < 0):
                continuous = False
            counts[side] += size
            blocks[side] += 1
        if proc.wait():
            raise RuntimeError(f"audio extraction failed: {''.join(tail).strip()}")
    offset = None
    if continuous and len(first) == 2:
        origin = timing_seconds(container.get("start_time"))
        track = timing_seconds(streams[0].get("start_time"))
        pts, hz = first["src"]
        sample, out_hz = first["wav"]
        try:
            with wave.open(str(wav), "rb") as handle:
                if (origin is not None and track is not None and track >= origin
                        and abs(pts / hz - (track - origin)) <= 0.000002 + 0.5 / hz
                        and abs(sample / out_hz - pts / hz) <= 0.5 / out_hz + 1e-9
                        and handle.getframerate() == out_hz == 16000 and handle.getnchannels() == 1
                        and handle.getnframes() == counts["wav"]
                        and abs(counts["src"] * out_hz - counts["wav"] * hz) <= hz):
                    offset = sample / out_hz
        except (EOFError, wave.Error):
            pass  # Keep the audio artifact, not a speculative time mapping.
    record = {"path": str(wav), "sha256": sha256_file(wav), "timeline_start_seconds": offset}
    if selected is not None:
        record["source_stream_index"] = selected["index"]
    return record


def cut_decisions(timestamps: list[float], duration: float, min_shot_duration: float, video_start: float = 0.0):
    last = video_start
    for timestamp in timestamps:
        if not video_start < timestamp < duration:
            yield timestamp, "at_video_boundary"
        elif min(timestamp - last, duration - timestamp) + 1e-9 < min_shot_duration:
            yield timestamp, "below_min_shot_duration"
        else:
            last = timestamp
            yield timestamp, None


def filter_scene_candidates(
    candidates: list[dict],
    timestamps: list[float],
    candidate_frames: dict[int, int],
    thumbnail_file: BinaryIO,
    offsets: dict[int, int],
    duration: float,
    *,
    flash_corr_threshold: float,
    min_shot_duration: float,
    video_start: float = 0.0,
) -> tuple[list[float], list[dict], list[tuple[int, int]]]:
    bypass = flash_corr_threshold >= 1.0
    frames = [candidate_frames.get(item["pts"]) for item in candidates]
    records = [
        {
            "timestamp": timestamps[index] if index is not None else item["timestamp"],
            "scene_score": item["scene_score"],
            "candidate_source": item.get("candidate_source", "ffmpeg_scene"),
            "similarity": None, "similarity_metric": None, "kept": True,
            "reason": "raw_scene_cut" if bypass else "verified_cut",
        }
        for index, item in zip(frames, candidates)
    ]
    flashes: list[tuple[int, int]] = []

    @lru_cache(maxsize=64)
    def sample(index: int) -> tuple[bytes, dict] | None:
        offset = offsets.get(index)
        if offset is None:
            return None
        thumbnail_file.seek(offset)
        rgb = thumbnail_file.read(THUMB_BYTES)
        return rgb, frame_luma_stats(rgb)

    def record_similarity(record: dict, score: float, metric: str) -> None:
        record.update(similarity=round(score, 4), similarity_metric=metric)

    def discard(record: dict, reason: str) -> None:
        record.update(kept=False, reason=reason)

    if not bypass:
        matched = [(record, index) for record, index in zip(records, frames) if index is not None and index > 0]
        paired: set[int] = set()
        washouts: set[int] = set()
        for position in range(len(matched) - 1):
            entrance, start = matched[position]
            exit_cut, stop = matched[position + 1]
            if start in paired or timestamps[stop] - timestamps[start] > MAX_FLASH_SECONDS:
                continue
            before = sample(start - 1)
            after = sample(stop)
            if before is None or after is None:
                continue
            during = [sample(index) for index in range(start, stop)]
            if not during or any(frame is None for frame in during):
                continue
            direction = exposure_direction(before[0], during[0][0])
            if not direction or not all(
                exposure_direction(before[0], rgb) == exposure_direction(after[0], rgb) == direction
                for rgb, _ in during
            ):
                continue
            washed = all(is_washout(stats, direction) for _, stats in during)
            lower = matched[position - 1][1] if position > 0 else 0
            upper = matched[position + 2][1] - 1 if position + 2 < len(matched) else len(timestamps) - 1
            motion = motion_across(start - 1, stop, lower, upper, timestamps, sample)
            score, metric = compare_frames(before, after, motion, timestamps[stop] - timestamps[start - 1])
            same_shot = score >= (max(0.98, flash_corr_threshold) if metric == "flat_rgb" else flash_corr_threshold)
            if not washed and not (same_shot and median(
                max(
                    compare_frames(before, frame, motion, timestamps[i] - timestamps[start - 1])[0],
                    compare_frames(frame, after, motion, timestamps[stop] - timestamps[i])[0],
                )
                for i, frame in enumerate(during, start=start)
            ) >= flash_corr_threshold):
                continue
            record_similarity(entrance, score, metric)
            record_similarity(exit_cut, score, metric)
            discard(entrance, "exposure_pulse" if same_shot else "merged_transition_burst")
            if same_shot:
                discard(exit_cut, "exposure_pulse")
                if washed:
                    washouts.add(direction)
            paired.update((start, stop))
            flashes.append((start, stop))

        # An edge may lack the return frame. A verified washout elsewhere in
        # the clip supplies the missing evidence for a repeated strobe.
        if matched and washouts:
            for record, index, start, stop, anchor_index in (
                (*matched[0], 0, matched[0][1], matched[0][1]),
                (*matched[-1], matched[-1][1], len(timestamps), matched[-1][1] - 1),
            ):
                end = timestamps[stop] if stop < len(timestamps) else duration
                if index in paired or end - timestamps[start] > MAX_FLASH_SECONDS:
                    continue
                anchor = sample(anchor_index)
                if anchor is None:
                    continue
                during = [sample(i) for i in range(start, stop)]
                if during and any(all(
                    frame is not None and is_washout(frame[1], direction)
                    and exposure_direction(anchor[0], frame[0]) == direction for frame in during
                ) for direction in washouts):
                    discard(record, "exposure_pulse_at_edge")
                    paired.add(index)
                    flashes.append((start, stop))

        for record, index in matched:
            if index in paired:
                continue
            before = sample(index - 1)
            after = sample(index)
            if before is None or after is None or not exposure_step(before[0], after[0]):
                continue
            score, metric = frame_structural_similarity(before[0], after[0])
            record_similarity(record, score, metric)
            if metric == "zncc_luma" and score >= flash_corr_threshold:
                discard(record, "exposure_or_color_step")

    kept = [item for item in records if item["kept"]]
    for record, (_, reason) in zip(kept, cut_decisions(
        [item["timestamp"] for item in kept], duration, min_shot_duration, video_start
    )):
        if reason:
            discard(record, reason)
    return [record["timestamp"] for record in records if record["kept"]], records, sorted(flashes)


def select_analysis_frames(
    timestamps: list[float], cuts: list[float], duration: float, flashes: list[tuple[int, int]],
    interval: float, max_frames: int,
) -> list[int]:
    """Prioritize the clean frame at either side of a cut within the sampling budget."""
    starts = [bisect_left(timestamps, value) for value in [0.0, *cuts]]
    stops = [*starts[1:], bisect_left(timestamps, duration)]
    clean = bytearray(b"\x01") * len(timestamps)
    for start, stop in flashes:
        clean[start:stop] = bytes(stop - start)
    openings, endings = [], []
    for start, stop in zip(starts, stops):
        opening = next((i for i in range(start, stop) if clean[i]), None)
        if opening is not None:
            openings.append(opening)
            endings.append(next(i for i in range(stop - 1, opening - 1, -1) if clean[i]))

    def spread(values: list[int], count: int) -> list[int]:
        if count <= 0:
            return []
        if len(values) <= count:
            return values
        if count == 1:
            return [values[len(values) // 2]]
        return [values[round(i * (len(values) - 1) / (count - 1))] for i in range(count)]

    if not openings:
        return [starts[0]] if starts[0] < stops[-1] else [0]
    endpoints = sorted(set(openings + endings))
    if len(endpoints) >= max_frames:
        outer = {endpoints[0], endpoints[-1]}
        inner = sorted(set(openings) - outer)
        selected = outer.union(spread(inner, max_frames - len(outer)))
        other = sorted(set(endings) - selected)
        return sorted(selected.union(spread(other, max_frames - len(selected))))

    regular = set()
    previous_bucket = None
    for index in range(starts[0], stops[-1]):
        if clean[index]:
            bucket = math.floor(timestamps[index] / interval + 1e-9)
            if bucket != previous_bucket:
                regular.add(index)
                previous_bucket = bucket
    return sorted(endpoints + spread(sorted(regular - set(endpoints)), max_frames - len(endpoints)))


def review_window(count: int, bounds: list[int] | None, tail: int | None, limit: int) -> range | None:
    """Select decoded frames, including flashes. Never thin an explicit interval."""
    if tail is not None:
        if tail <= 0:
            raise ValueError("--tail-frames must be positive")
        bounds = [max(0, count - tail), count]
    if bounds is None:
        return None
    first, stop = bounds
    if not 0 <= first < stop <= count:
        raise ValueError(f"expected 0 <= FIRST < STOP <= {count} decoded frames")
    if stop - first > limit:
        raise ValueError(f"window needs {stop - first} frames; raise --max-frames or narrow the window")
    return range(first, stop)


def run_frame_filter(command: list[str]) -> None:
    """Load the select filter from a local file on modern and legacy FFmpeg."""
    result = run(command, check=False)
    if result.returncode:
        # FFmpeg 7 supports the file-argument syntax; FFmpeg 9 removed
        # -filter_script. Older versions may reject the new option before
        # starting decoding. Retry only that explicit parser-level error.
        if "unrecognized option '/filter:v'" in result.stderr.casefold():
            legacy = command.copy()
            legacy[legacy.index("-/filter:v")] = "-filter_script:v"
            result = run(legacy, check=False)
        if result.returncode:
            raise RuntimeError(f"FFmpeg frame extraction failed (exit {result.returncode}): "
                               f"{result.stderr.strip()}")


def extract_analysis_frames(
    ffmpeg: str, video: Path, frames_dir: Path, timestamps: list[float], indices: list[int],
    display_size: tuple[int, int] | None = None,
) -> list[dict]:
    with tempfile.TemporaryDirectory(dir=frames_dir) as temporary:
        stage = Path(temporary)
        expression = "+".join(f"eq(n\\,{index})" for index in indices)
        filter_file = stage / "frames.filter"
        scale = (f"scale={display_size[0]}:{display_size[1]},setsar=1" if display_size else
                 "scale=1280:-2:force_original_aspect_ratio=decrease")
        filter_file.write_text(f"select={expression},{scale}", encoding="ascii")
        run_frame_filter([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", str(video),
            "-map", "0:v:0", "-an", "-/filter:v", str(filter_file), "-fps_mode", "passthrough",
            "-frames:v", str(len(indices)), "-strict", "unofficial", "-q:v", "2",
            str(stage / "%08d.jpg"),
        ])
        paths = sorted(stage.glob("*.jpg"))
        if len(paths) != len(indices):
            raise RuntimeError("FFmpeg did not extract all selected display frames")
        extracted = []
        for number, (index, staged) in enumerate(zip(indices, paths), start=1):
            timestamp = timestamps[index]
            destination = frames_dir / f"frame_{number:04d}_{timestamp:010.3f}s.jpg"
            digest = sha256_file(staged)
            staged.replace(destination)
            extracted.append({"source_index": index, "timestamp": timestamp, "path": str(destination), "sha256": digest})
        return extracted


def build_shot_intervals(
    scene_timestamps: list[float],
    duration: float,
    extracted_frames: list[dict],
    *,
    min_shot_duration: float = 0.0,
    video_start: float = 0.0,
) -> list[dict]:
    """Partition the timeline into half-open intervals and attach only in-shot frames."""
    cuts = [ts for ts, reason in cut_decisions(sorted(set(scene_timestamps)), duration, min_shot_duration, video_start)
            if reason is None]
    boundaries = [video_start, *cuts, duration]
    frames = sorted(extracted_frames, key=lambda item: item["timestamp"])
    timestamps = [frame["timestamp"] for frame in frames]
    intervals = []
    for index, (start, end) in enumerate(zip(boundaries, boundaries[1:]), start=1):
        first = bisect_left(timestamps, start)
        stop = bisect_left(timestamps, end)
        opening = frames[first] if first < stop else None
        ending = frames[stop - 1] if first < stop else None
        intervals.append({
            "shot_index": index, "start": start, "end": end, "duration": round(end - start, 9),
            "opening_frame": opening["path"] if opening else None,
            "opening_timestamp": opening["timestamp"] if opening else None,
            "ending_frame": ending["path"] if ending else None,
            "ending_timestamp": ending["timestamp"] if ending else None,
        })
    return intervals


def _escape_drawtext(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def build_contact_sheets(
    ffmpeg: str,
    extracted_frames: list[dict],
    output_dir: Path,
    *,
    cols: int,
    rows: int,
    tile_width: int,
) -> list[dict]:
    """Stitch extracted frames into timestamped grid contact sheet(s)."""
    if not extracted_frames:
        return []
    sheets_dir = output_dir / "contact_sheets"
    sheets_dir.mkdir(exist_ok=True)
    per_sheet = cols * rows
    sheets: list[dict] = []

    # Windows FFmpeg builds can have drawtext but no default fontconfig setup.
    font = Path(os.environ.get("SystemRoot", "C:/Windows")) / "Fonts/arial.ttf"
    font_arg = (f"fontfile='{_escape_drawtext(font.as_posix())}':"
                if os.name == "nt" and font.is_file() else "")
    with tempfile.TemporaryDirectory(prefix="vpr_sheet_") as tmp_name:
        tmp_dir = Path(tmp_name)
        drawtext_supported = True
        for sheet_index in range(0, len(extracted_frames), per_sheet):
            chunk = extracted_frames[sheet_index : sheet_index + per_sheet]
            sheet_num = (sheet_index // per_sheet) + 1
            tile_paths = [tmp_dir / f"s{sheet_num:02d}_t{local_idx:03d}.jpg"
                          for local_idx in range(1, len(chunk) + 1)]

            def prepare_tiles(burn_timestamp: bool) -> bool:
                for local_idx, (frame, tile_out) in enumerate(zip(chunk, tile_paths), start=1):
                    src = Path(frame["path"])
                    # A failed earlier pass may have produced a partial file. Require fresh output.
                    tile_out.unlink(missing_ok=True)
                    vf = f"scale={tile_width}:-2:force_original_aspect_ratio=decrease"
                    if burn_timestamp:
                        tag = f"f{frame['source_index']}" if "source_index" in frame else f"#{sheet_index + local_idx:02d}"
                        label = _escape_drawtext(f"{tag} {float(frame['timestamp']):06.3f}s")
                        vf += (
                            f",drawtext={font_arg}text='{label}':x=10:y=10:fontsize=20:fontcolor=white:"
                            f"box=1:boxcolor=black@0.65:boxborderw=5"
                        )
                    res = run(
                        [
                            ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                            "-i", str(src), "-vf", vf, "-strict", "unofficial", "-q:v", "2", str(tile_out),
                        ],
                        check=False,
                    )
                    if res.returncode != 0 or not tile_out.is_file():
                        if burn_timestamp:
                            return False
                        raise RuntimeError(f"contact-sheet tile prep failed for {src}: {res.stderr.strip()}")
                return True

            if drawtext_supported:
                drawtext_supported = prepare_tiles(burn_timestamp=True)
            if not drawtext_supported:
                # Rebuild the entire current sheet from the unmodified source frames.
                # Subsequent sheets also skip the unsupported/failed timestamp filter.
                prepare_tiles(burn_timestamp=False)

            actual_rows = math.ceil(len(tile_paths) / cols)
            sheet_path = sheets_dir / f"contact_sheet_{sheet_num:02d}.jpg"
            pattern = str(tmp_dir / f"s{sheet_num:02d}_t%03d.jpg")
            stitch = run(
                [
                    ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                    "-i", pattern,
                    "-vf", f"tile={cols}x{actual_rows}:margin=8:padding=8:color=0x18181b",
                    "-frames:v", "1", "-strict", "unofficial", "-q:v", "2", str(sheet_path),
                ],
                check=False,
            )
            if stitch.returncode != 0 or not sheet_path.is_file():
                raise RuntimeError(f"contact sheet generation failed: {stitch.stderr.strip()}")
            sheets.append(
                {
                    "sheet_index": sheet_num,
                    "path": str(sheet_path),
                    "sha256": sha256_file(sheet_path),
                    "grid": f"{cols}x{actual_rows}",
                    "timestamp_burned": drawtext_supported,
                    "frame_count": len(chunk),
                    "timestamps": [float(frame["timestamp"]) for frame in chunk],
                }
            )
    return sheets


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=("A positive video-track or container duration is required. With only container duration, "
                "use the decoded last frame's duration when available. "
                "Only an undelayed single-stream video can fall back to container duration."),
    )
    parser.add_argument("video", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    sampling = parser.add_mutually_exclusive_group()
    sampling.add_argument("--interval", type=float, default=1.0, help="Regular sampling interval in seconds")
    sampling.add_argument("--frame-range", type=int, nargs=2, metavar=("FIRST", "STOP"),
                          help="Only extract decoded frames FIRST through STOP-1 (zero-based, includes flashes)")
    sampling.add_argument("--tail-frames", type=int, metavar="N",
                          help="Extract the final N decoded frames, or the full clip if shorter")
    parser.add_argument("--scene-threshold", type=float, default=0.30, help="FFmpeg scene-change threshold")
    parser.add_argument(
        "--min-shot-duration",
        type=float,
        default=0.0,
        help="Optional minimum shot duration in seconds (default 0 preserves short shots)",
    )
    parser.add_argument(
        "--flash-corr-threshold",
        type=float,
        default=0.85,
        help="Structural similarity threshold for exposure changes (1.0 disables the flash filter)",
    )
    parser.add_argument("--max-frames", type=int, default=48)
    parser.add_argument("--extract-audio", action="store_true", help="Extract 16 kHz mono WAV when audio exists")
    parser.add_argument("--audio-stream-index", type=int, metavar="N", action="append",
                        help="With --extract-audio, select ffprobe's absolute audio stream index (not audio order)")
    parser.add_argument("--contact-sheet", action="store_true", help="Generate timestamped grid contact sheet(s)")
    parser.add_argument("--sheet-cols", type=int, default=4, help="Columns per contact sheet")
    parser.add_argument("--sheet-rows", type=int, default=3, help="Max rows per contact sheet")
    parser.add_argument("--sheet-tile-width", type=int, default=480, help="Tile width in pixels for contact sheets")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    video = args.video.resolve()
    output_dir = args.output_dir.resolve()
    manifest_path = output_dir / "video_manifest.json"

    if args.audio_stream_index is not None:
        if not args.extract_audio:
            parser.error("--audio-stream-index requires --extract-audio")
        if len(args.audio_stream_index) != 1:
            parser.error("select only one --audio-stream-index per extraction")
    if not video.is_file():
        parser.error(f"video not found: {video}")
    if not math.isfinite(args.interval) or args.interval <= 0 or args.max_frames < 2 or not 0 <= args.scene_threshold <= 1:
        parser.error("interval must be > 0, max-frames >= 2, and scene-threshold within [0, 1]")
    if (not math.isfinite(args.min_shot_duration)
            or args.min_shot_duration < 0 or not 0 <= args.flash_corr_threshold <= 1):
        parser.error("min-shot-duration must be >= 0 and flash-corr-threshold within [0, 1]")
    if args.sheet_cols < 1 or args.sheet_rows < 1 or args.sheet_tile_width < 64:
        parser.error("sheet-cols >= 1, sheet-rows >= 1, and sheet-tile-width >= 64 are required")
    if manifest_path.exists() and not args.overwrite:
        parser.error(f"manifest already exists: {manifest_path}; use --overwrite for a deliberate rerun")

    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        parser.error("ffprobe and ffmpeg must both be available on PATH")

    probe = run([
        ffprobe,
        "-v", "error",
        "-show_streams",
        "-show_format",
        "-of", "json",
        str(video),
    ])
    metadata = json.loads(probe.stdout)
    streams = metadata.get("streams", [])
    video_stream = next((item for item in streams if item.get("codec_type") == "video"), None)
    if video_stream is None:
        parser.error("input contains no video stream")
    audio_streams = [item for item in streams if item.get("codec_type") == "audio"]
    selected_audio = None
    if args.audio_stream_index is not None:
        index = args.audio_stream_index[0]
        selected_audio = next((item for item in audio_streams if item.get("index") == index), None)
        if selected_audio is None:
            parser.error("--audio-stream-index must match an audio stream's absolute ffprobe index")
    container = metadata.get("format", {})
    try:
        video_length = timing_seconds(video_stream.get("duration"))
        container_length = timing_seconds(container.get("duration"))
    except ValueError as exc:
        parser.error(str(exc))
    reported_length = video_length if video_length is not None else container_length
    # Raw demuxers can synthesize plausible frame timestamps and durations
    # from an assumed rate. Keep the original duration-evidence gate.
    if reported_length is None or reported_length <= 0:
        parser.error("could not determine a positive duration")

    sar = video_stream.get("sample_aspect_ratio")
    if not sar or sar in ("N/A", "0:1"):
        parser.error("cannot verify display geometry; confirm pixel aspect before framing")
    rotation_ccw = stream_rotation_ccw(video_stream, container)
    if rotation_ccw is None:
        parser.error("cannot verify display rotation geometry; check display matrix, reflection or rotation tags first")
    if sar != "1:1" and rotation_ccw != 0:
        parser.error("cannot verify anamorphic geometry with a display transform; check orientation first")

    fps = parse_rate(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate"))
    raw_candidates = detect_scene_candidates(
        ffmpeg, video, args.scene_threshold, raw_only=args.flash_corr_threshold >= 1.0,
    )
    with tempfile.TemporaryFile() as thumbnails:
        frame_times, candidate_frames, offsets, terminal_end = scan_video_frames(
            ffmpeg, video, raw_candidates, thumbnails, retain_context=args.flash_corr_threshold < 1.0,
            stream=video_stream,
        )
        verify_frame_geometry(
            ffprobe, video, video_stream, len(frame_times), expected_rotation=rotation_ccw,
        )
        video_start = frame_times[0]
        verify_video_start(video_stream, container, video_start)
        duration, duration_basis = video_end(
            video_start, frame_times[-1], video_length, terminal_end, container_length,
            video_stream.get("time_base"), single_stream=len(streams) == 1,
        )
        scene_times, scene_candidates, flashes = filter_scene_candidates(
            raw_candidates, frame_times, candidate_frames, thumbnails, offsets, duration,
            flash_corr_threshold=args.flash_corr_threshold, min_shot_duration=args.min_shot_duration,
            video_start=video_start,
        )
    source = {
        "path": str(video), "sha256": sha256_file(video), "duration_seconds": duration,
        "video_start_seconds": video_start, "video_duration_seconds": video_length,
        "duration_basis": duration_basis, "fps": fps,
        "width": video_stream.get("width"), "height": video_stream.get("height"),
        "video_codec": video_stream.get("codec_name"), "has_audio": bool(audio_streams),
        "audio_codecs": [item.get("codec_name") for item in audio_streams],
    }
    display_size = None
    if sar != "1:1" or rotation_ccw != 0:
        geometry, display_size = display_geometry(source, sar, rotation_ccw=rotation_ccw)
        if sar != "1:1" and geometry["display_aspect_ratio"] != video_stream.get("display_aspect_ratio"):
            raise ValueError("conflicting stream geometry; check display and sample aspect ratios")
        source["verified_geometry"] = geometry
    window = review_window(len(frame_times), args.frame_range, args.tail_frames, args.max_frames)
    indices = (list(window) if window is not None else
               select_analysis_frames(frame_times, scene_times, duration, flashes, args.interval, args.max_frames))
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    extracted = extract_analysis_frames(ffmpeg, video, frames_dir, frame_times, indices, display_size)

    audio_path = None
    if args.extract_audio and audio_streams:
        audio_file = output_dir / "audio_16khz_mono.wav"
        audio_path = extract_audio(ffmpeg, video, audio_file, audio_streams, container, video_stream,
                                   selected=selected_audio)

    contact_sheets = []
    if args.contact_sheet:
        contact_sheets = build_contact_sheets(
            ffmpeg,
            extracted,
            output_dir,
            cols=args.sheet_cols,
            rows=args.sheet_rows,
            tile_width=args.sheet_tile_width,
        )

    shot_intervals = build_shot_intervals(scene_times, duration, extracted, video_start=video_start)

    manifest = {
        "manifest_version": "1.2",
        "source": source,
        "sampling": {
            "interval_seconds": args.interval if window is None else None,
            "decoded_frame_count": len(frame_times),
            "frame_range": [window.start, window.stop] if window is not None else None,
            "scene_threshold": args.scene_threshold,
            "min_shot_duration": args.min_shot_duration,
            "flash_corr_threshold": args.flash_corr_threshold,
            "scene_timestamps": scene_times,
            "scene_candidates": scene_candidates,
            "selected_timestamps": [frame["timestamp"] for frame in extracted],
            "max_frames": args.max_frames,
        },
        "shot_intervals": shot_intervals,
        "frames": extracted,
        "contact_sheets": contact_sheets,
        "audio": audio_path,
    }
    temporary = manifest_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(manifest_path)
    print(manifest_path)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.SubprocessError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
