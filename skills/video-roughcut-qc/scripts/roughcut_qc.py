#!/usr/bin/env python3
"""Offline rough cuts: inspect, check the edges, plan, then optionally render."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from threading import Timer


class Hold(Exception):
    def __init__(self, reason, **details):
        self.report = dict(status="hold", reason=reason, **details)
        super().__init__(reason)


def require(condition, reason, **details):
    if not condition:
        raise Hold(reason, **details)


def number(value):
    try:
        n = float(value)
        if math.isfinite(n):
            return n
    except (TypeError, ValueError, OverflowError):
        pass
    return None


def ratio(value):
    if not re.fullmatch(r"[0-9]{1,10}(?:[/.][0-9]{1,10})?", str(value)):
        return None
    try:
        n = Fraction(str(value))
        if 0 < n <= 1000000000:
            return n
    except (ValueError, ZeroDivisionError):
        pass
    return None


def rate(value):
    n = ratio(value)
    if not n or not 1 <= n <= 120 or n.denominator > 100000:
        raise argparse.ArgumentTypeError("use 1..120 fps, e.g. 25 or 30000/1001")
    return n


def size(value):
    m = re.fullmatch(r"(\d{1,4})[xX](\d{1,4})", value)
    if not m or min(map(int, m.groups())) <= 0:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT")
    return tuple(map(int, m.groups()))


def seconds(value):
    n = number(value)
    if not n or not 0 < n < 86400:
        raise argparse.ArgumentTypeError("use a positive duration in seconds (<86400)")
    return n


def media_environment():
    env = dict(os.environ, LC_ALL="C", AV_LOG_FORCE_NOCOLOR="1")
    for key in ("FFREPORT", "AV_LOG_FORCE_COLOR"):
        env.pop(key, None)
    return env


def run(argv, *, cwd=None):
    p = subprocess.run(argv, shell=False, stdin=subprocess.DEVNULL, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=600, env=media_environment(), cwd=cwd)
    require(p.returncode == 0, f"{Path(argv[0]).name} failed", diagnostic=p.stderr[-1200:])
    return p


def preflight(tools=("ffprobe", "ffmpeg")):
    versions = {}
    for tool in tools:
        path = shutil.which(tool)
        require(path, f"missing {tool} on PATH; supply a local FFmpeg installation")
        first = run([path, "-version"]).stdout.splitlines()
        require(first and first[0].startswith(tool + " version "), f"cannot identify {tool}")
        versions[tool] = first[0]
    return versions


def parse_capabilities(option, listing):
    if option == "-filters":
        # FFmpeg 7.x prints 3 flag columns; 8.1+ prints 2. Both precede a name
        # and pad types such as A->A or V->V. Legend rows ("T.. = ...") lack pads.
        return set(re.findall(r"(?m)^\s*[A-Z.]{2,3}\s+(\w+)\s+[AVN|]+->[AVN|]+\s", listing))
    if option == "-encoders":
        return set(re.findall(r"(?m)^\s*[VAS][A-Z.]{5}\s+(\w+)\s", listing))
    raise ValueError(f"unsupported FFmpeg capability option: {option}")


def capabilities(option):
    listing = run(["ffmpeg", "-hide_banner", option]).stdout
    return parse_capabilities(option, listing)


# Exact nine-decimal RGB rows occupy 36 bytes each; 65³ needs 9,886,500
# bytes plus the short fixed header. Keep a bounded read even after stat.
MAX_LUT_BYTES = 10_000_000


def local(name, *, output=False, listing=False, lut=False, base=None):
    require(isinstance(name, str) and name.strip() and not any(c in name for c in "\x00\r\n")
            and not name.replace("\\", "/").startswith("//") and "://" not in name
            and (":" not in name[len(Path(name).drive):] if os.name == "nt"
                 else not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", name)),
            "use a local file, not a URL, network share or multiline path")
    p = Path(name)
    if base is not None and not p.is_absolute():
        require(not p.drive and not p.root, "use relative paths or absolute local paths")
        p = base / p
    # Never follow the destination leaf: even a broken symlink is occupied.
    if output:
        try:
            p = p.parent.resolve(strict=True) / p.name
        except FileNotFoundError:
            raise Hold("output parent folder does not exist; create it first", parent=str(p.parent))
        require(p.parent.is_dir() and p.suffix.lower() == ".mp4", "choose a new .mp4 in a local folder")
        require(not os.path.lexists(p), "destination already exists (possibly an input or alias)")
    else:
        p = p.resolve(strict=True)
        if listing:
            require(p.is_file() and p.suffix.lower() == ".json" and p.stat().st_size <= 262144,
                    "expected a local .json manifest up to 256 KiB")
        elif lut:
            require(p.is_file() and p.suffix.lower() == ".cube" and p.stat().st_size <= MAX_LUT_BYTES,
                    f"expected one local Framecraft .cube up to {MAX_LUT_BYTES} bytes")
        else:
            require(p.is_file() and p.suffix.lower() in (".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi"),
                    "expected a local MP4/M4V/MOV/MKV/WebM/AVI video")
    require(not any(c in str(p) for c in "\r\n") and not p.as_posix().startswith("//"),
            "local single-line paths only")
    return p


def source(path):
    return ["-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi",
            "-i", str(path)]


def ffprobe(path, *options):
    return json.loads(run(["ffprobe", "-v", "error", "-of", "json",
                           *options, *source(path)]).stdout)


# ffprobe rounds the scalar angle. Even a reflection can report "90".
QUARTER_TURNS = {
    90: "00000000: 0 -65536 0 00000001: 65536 0 0 00000002: 0 0 1073741824".split(),
    -90: "00000000: 0 65536 0 00000001: -65536 0 0 00000002: 0 0 1073741824".split(),
}


def stream_rotation(video, fmt):
    if any(k.lower() in ("rotate", "rotation") for item in (video, fmt) for k in item.get("tags", {})):
        return None
    sides = video.get("side_data_list", [])
    if not sides:
        return 0
    angle = sides[0].get("rotation")
    if (len(sides) == 1 and sides[0].get("side_data_type") == "Display Matrix"
            and angle in QUARTER_TURNS and sides[0].get("displaymatrix", "").split() == QUARTER_TURNS[angle]):
        return angle
    return None


def frame_matches(line, geometry, angle):
    # Compact format escapes newlines within the matrix. Ignore only FFmpeg's
    # separate unregistered user-data label, never another transform.
    fields = line.rstrip("\r\n").split("|")
    if fields[:3] != geometry:
        return False
    side = [x for x in fields[3:] if x != "H.26[45] User Data Unregistered SEI message"]
    if not angle:
        return not side
    return (len(side) == 3 and side[0] == "3x3 displaymatrix" and side[2] == str(angle)
            and side[1].replace("\\n", " ").split() == QUARTER_TURNS[angle])


def scan_orientation(info, angle, limit):
    # Stream metadata alone misses display-orientation SEI, including a change
    # on a later keyframe. Read one bounded row per frame, not a whole JSON dump.
    fields = "frame=width,height,sample_aspect_ratio:frame_side_data=side_data_type,displaymatrix,rotation"
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-of", "compact=p=0:nk=1",
           "-show_entries", fields, *source(info["path"])]
    geometry = [str(info["width"]), str(info["height"]), info["sample_aspect_ratio"] or "N/A"]
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace", env=media_environment()) as p:
        timer = Timer(600, p.kill)
        timer.start()
        try:
            count = 0
            for line in iter(lambda: p.stdout.readline(4096), ""):
                count += 1
                if count > limit or len(line) >= 4096 or not frame_matches(line, geometry, angle):
                    return None
            return count if p.wait() == 0 else None
        finally:
            timer.cancel()
            if p.poll() is None:
                p.kill()


def checked_display(info, expected_frames, limit=32 * 600 * 120):
    angle = info["stream_rotation_ccw"]
    count = scan_orientation(info, angle, limit) if angle is not None else None
    if not count or (expected_frames is not None and count != expected_frames):
        return dict(state="review", rotation_ccw=None, dimensions=None, frames_checked=None)
    dimensions = [info["width"], info["height"]] if info["sample_aspect_ratio"] == "1:1" else None
    if angle and dimensions:
        dimensions.reverse()
    return dict(state="checked", rotation_ccw=angle, dimensions=dimensions, frames_checked=count)


def probe(path):
    doc = ffprobe(path, "-show_streams", "-show_format", "-show_chapters",
                  "-show_data_hash", "sha256")
    streams, fmt = doc.get("streams", []), doc.get("format", {})
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    require(len(videos) == 1 and not videos[0].get("disposition", {}).get("attached_pic")
            and len(audio) <= 1, "need one picture track and at most one audio track; select tracks first")
    v, a = videos[0], audio[0] if audio else {}
    fps = ratio(v.get("avg_frame_rate"))
    duration = number(v.get("duration"))
    container = number(fmt.get("duration"))
    require((duration or container or 0) > 0 and fps and v.get("width") and v.get("height"),
            "duration, dimensions or average frame rate unknown")
    report = dict(path=str(path), duration_s=duration or container,
                  duration_source="video" if duration else "container",
                  container_duration_s=container, video_start_s=number(v.get("start_time")),
                  sample_aspect_ratio=v.get("sample_aspect_ratio"), stream_rotation_ccw=stream_rotation(v, fmt),
                  width=v["width"], height=v["height"], fps=float(fps), fps_fraction=str(fps),
                  nominal_fps=v.get("r_frame_rate"), video_codec=v.get("codec_name"),
                  audio_present=bool(a), audio_codec=a.get("codec_name"), channels=a.get("channels"),
                  sample_rate_hz=number(a.get("sample_rate")), audio_start_s=number(a.get("start_time")),
                  audio_duration_s=number(a.get("duration")))
    return report, doc


def loudness(log, present, enabled):
    result = dict(method="ebur128", integrated_lufs=None, true_peak_dbtp=None)
    if not present or not enabled:
        return dict(result, state="no_audio" if not present else "filter_unavailable")
    matches = re.findall(r"Summary:\s+Integrated loudness:\s+I:\s+(\S+) LUFS", log)
    peaks = re.findall(r"True peak:\s+Peak:\s+(\S+) dBFS", log)
    if peaks:
        result["true_peak_dbtp"] = number(peaks[-1])
    if not matches:
        return dict(result, state="no_summary")
    value = number(matches[-1])
    if value is None or value <= -70:
        return dict(result, state="below_gate_or_too_short")
    return dict(result, state="measured", integrated_lufs=value)


def edges(log, info):
    def intervals(kind, pairs, duration, tolerance):
        return [dict(kind=kind, start_s=a, end_s=b, at_start=a <= 0.001,
                     at_end=None if duration is None else b >= duration - tolerance)
                for start, end in pairs if (a := number(start)) is not None
                and (b := number(end)) is not None and b >= a]

    black = re.findall(r"\[(?:Parsed_)?blackdetect(?:_\d+)? [^\]]+\] black_start:(\S+) black_end:(\S+)", log)
    # At EOF blackdetect reports the last frame's PTS, not its end time.
    events = intervals("black", black, info["duration_s"], 1 / info["fps"] + 0.002)
    if info["audio_present"]:
        prefix = r"\[(?:Parsed_)?silencedetect(?:_\d+)? [^\]]+\] "
        starts = re.findall(prefix + r"silence_start:\s*(\S+)", log)
        ends = re.findall(prefix + r"silence_end:\s*(\S+)", log)
        require(len(starts) == len(ends), "incomplete silence analysis")
        events += intervals("silence", zip(starts, ends), info["audio_duration_s"], 0.025)
    return events


def cadence_grid(rows, video, frames, target):
    """Check decoded presentation boundaries, not packet order or a nominal rate."""
    base = ratio(video.get("time_base"))
    start, length = video.get("start_pts"), video.get("duration_ts")
    require(base and type(start) is int and type(length) is int and length > 0
            and 3 <= frames <= 32 * 600 * 120 and str(frames) == video.get("nb_frames"),
            "cadence unverified: need video clock, bounds and 3..2304000 confirmed frames")
    period = 1 / (base * target)
    require(period >= 1, "cadence unverified: video time base too coarse for target")
    num, den = period.numerator, period.denominator

    def boundaries():
        count = 0
        for count, row in enumerate(rows, 1):
            match = re.fullmatch(r"pts=(-?[0-9]{1,19})\|duration=([1-9][0-9]{0,18})\|*", row.rstrip("\r\n"))
            require(count <= frames and len(row) < 256 and match,
                    "cadence unverified: missing or malformed frame timing", frame=count)
            pts, duration = map(int, match.groups())
            if count == 1:
                require(pts == start, "cadence unverified: video start conflicts with first PTS")
            else:
                yield pts, None
        require(count == frames, "cadence unverified: incomplete frame scan")
        yield start + length, duration

    previous = start
    low = high = longest = 0
    shortest = length
    first = None
    for index, (end, last_duration) in enumerate(boundaries(), 1):
        ticks = end - previous
        require(ticks > 0, "cadence unverified: repeated or reversed boundary", frame=index)
        shortest, longest = min(shortest, ticks), max(longest, ticks)
        error = (end - start) * den - index * num
        # One common rounding phase must explain every PTS. A spread of one
        # tick or more cannot come from quantizing the same regular grid.
        low, high = min(low, error), max(high, error)
        if last_duration is not None:
            # A separately rescaled last duration may differ by one tick.
            # Accept that ambiguity only on a complete, quantized grid.
            require(ticks == last_duration or (high - low < den and abs(last_duration * den - num) < den),
                    "cadence unverified: conflicting video end")
            # If only the end is off-grid, independently rounded tail and
            # total lengths can leave no common phase. Do not guess which.
            if first is None and high - low >= den and abs(error) < den and abs(ticks * den - num) < den:
                raise Hold("cadence unverified: possible independent rounding at video end")
        if high - low >= den and first is None:
            first = dict(frame=index, start_s=float((previous - start) * base), duration_ticks=ticks)
        previous = end
    return dict(state="mismatch" if first else "compatible", expected_fps=str(target),
                time_base=str(base), frames_checked=frames, min_ticks=shortest, max_ticks=longest,
                last_duration_ticks=last_duration, last_interval_ticks=ticks, first_mismatch=first)


def scan_frames(path, stream, fields, label, check, *args, ignore_edits=False):
    # Only for explicit verify checks. Stream bounded rows instead of buffering the clip.
    cmd = ["ffprobe", "-v", "error", "-select_streams", stream, "-of", "compact=p=0:nk=0",
           "-show_entries", fields, *(["-ignore_editlist", "1"] if ignore_edits else []), *source(path)]
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace", env=media_environment()) as p:
        timer = Timer(600, p.kill)
        timer.start()
        try:
            report = check(iter(lambda: p.stdout.readline(256), ""), *args)
            require(p.wait() == 0, f"{label} unverified: frame probe failed")
            return report
        finally:
            timer.cancel()
            if p.poll() is None:
                p.kill()


def scan_cadence(path, video, frames, target):
    return scan_frames(path, "v:0", "frame=pts,duration", "cadence", cadence_grid, video, frames, target)


STEREO_THRESHOLD_DBFS = -50


def stereo_frames(rows, expected_samples, timeline=None):
    total = frames = next_byte = 0
    for frames, row in enumerate(rows, 1):
        if timeline is not None:
            timing = re.match(r"pts=(\d+)\|duration=(\d+)\|pkt_pos=(\d+)\|pkt_size=(\d+)\|sample_fmt=s16\|", row)
            require(len(row) < 256 and timing, "mono window: unknown PCM frame timing", frame=frames)
            pts, duration, offset, size = map(int, timing.groups())
            timeline.update(row.encode())
            row = row[timing.end():]
        match = re.fullmatch(r"nb_samples=([1-9][0-9]{0,9})\|channels=2\|channel_layout=stereo\|*",
                             row.rstrip("\r\n"))
        require(len(row) < 256 and match, "stereo signal unverified: check audio frame layout", frame=frames)
        if timeline is not None:
            require(pts == total and duration == int(match[1]) and size == 4 * duration and offset >= next_byte,
                    "mono window: discontinuous or repeated PCM; check MOV edits", frame=frames)
            require(total + duration <= expected_samples, "mono window: extra PCM samples; check MOV edits")
            next_byte = offset + size
        total += int(match[1])
    if timeline is not None:
        require(total == expected_samples, "mono window: incomplete PCM; check MOV edits or truncation")
    require(total == expected_samples, "stereo signal unverified: frame and meter sample counts differ",
            frame_samples=total, meter_samples=expected_samples)
    return frames


def stereo_signal(log, info, doc):
    """A sample peak on each side, not the mix's true peak or a duration test."""
    if not info["audio_present"]:
        return dict(state="mismatch", reason="no_audio")
    count = info["channels"]
    require(type(count) is int and count > 0, "stereo signal unverified: unknown channel count")
    if count != 2:
        return dict(state="mismatch", reason="not_two_channels")
    audio = next(s for s in doc["streams"] if s["codec_type"] == "audio")
    require(audio.get("channel_layout") == "stereo", "stereo signal unverified: need confirmed L/R layout")

    # One complete summary from one filter instance. Reinitialization mid-clip
    # must not turn an excerpt's peaks into a claim about the full decode.
    rows = re.findall(r"(?m)^\[((?:Parsed_)?astats(?:_\d+)? @ [^\]\r\n]+)\] ([^\r\n]*)$", log)
    summary = "\n".join(line for _, line in rows)
    match = re.fullmatch(r"Channel: 1\nPeak level dB: (\S+)\nChannel: 2\nPeak level dB: (\S+)\n"
                         r"Overall\nNumber of samples: ([1-9][0-9]{0,18})\n"
                         r"Number of NaNs: 0(?:\.0+)?\nNumber of Infs: 0(?:\.0+)?", summary)
    require(match and len({instance for instance, _ in rows}) == 1,
            "stereo signal unverified: need one complete, finite astats summary")
    samples = int(match[3])
    duration, hz = info["audio_duration_s"], info["sample_rate_hz"]
    # Allow track clock rounding and trailing encoder padding, not missing audio.
    require(hz and hz > 0 and (duration is None or (duration > 0 and samples + 1 >= duration * hz)),
            "stereo signal unverified: decoded samples do not cover the declared audio duration",
            samples_per_channel=samples, audio_duration_s=duration, sample_rate_hz=hz)
    sides = {}
    for side, raw in zip(("left", "right"), match.group(1, 2)):
        peak = number(raw)
        require(peak is not None or raw == "-inf", "stereo signal unverified: invalid peak")
        sides[side] = dict(sample_peak_dbfs=peak, zero_peak=raw == "-inf",
                           above_threshold=peak is not None and peak > STEREO_THRESHOLD_DBFS)
    weak = [side for side, result in sides.items() if not result["above_threshold"]]
    return dict(state="mismatch" if weak else "compatible", method="astats", samples_per_channel=samples,
                threshold_dbfs=STEREO_THRESHOLD_DBFS, sides=sides, at_or_below_threshold=weak)


def mono_window(path, info, doc, windows, filters):
    """Equal-weight fold loss in one agreed audio span. Never infer cue identity."""
    require(len(windows) == 1 and all(re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,9})?", x) for x in windows[0]),
            "mono window: supply one START END MAX_LOSS_DB as nonnegative decimals")
    start, end, limit = map(Fraction, windows[0])
    audio = next((s for s in doc["streams"] if s["codec_type"] == "audio"), {})
    video = next(s for s in doc["streams"] if s["codec_type"] == "video")
    require(path.suffix.lower() == ".mov" and doc["format"].get("format_name", "").startswith("mov,")
            and info["channels"] == 2 and audio.get("channel_layout") == "stereo"
            and audio.get("codec_name") == "pcm_s16le" and not audio.get("side_data_list") and "atrim" in filters,
            "mono window: need confirmed stereo PCM16LE MOV without audio side data and FFmpeg atrim")
    hz, samples = int(audio.get("sample_rate") or 0), audio.get("duration_ts")
    base, ticks = ratio(video.get("time_base")), video.get("duration_ts")
    require(video.get("start_pts") == audio.get("start_pts") == 0 and base and type(ticks) is int
            and 0 < ticks * base <= 600 and 0 < hz <= 192000 and audio.get("time_base") == f"1/{hz}"
            and type(samples) is int and 0 < samples <= 600 * hz and audio.get("nb_frames") == str(samples),
            "mono window: need zero-based video and PCM clocks up to 600s; check MOV edits and sample count")
    first, stop = start * hz, end * hz
    require(0 < end - start <= 10 and end <= ticks * base and stop <= samples
            and first.denominator == stop.denominator == 1,
            "mono window: use exact sample boundaries in both tracks, START < END, up to 10s")
    # Reject edits that move samples even when the presented duration is unchanged.
    fields = "frame=pts,duration,pkt_pos,pkt_size,sample_fmt,nb_samples,channels,channel_layout"
    normal, raw = hashlib.sha256(), hashlib.sha256()
    for clock in (normal, raw):
        scan_frames(path, "a:0", fields, "mono window", stereo_frames, samples, clock, ignore_edits=clock is raw)
    require(normal.digest() == raw.digest(), "mono window: MOV edit list alters audio frame timing or source")

    # Bound the binary pipe, not just the time requested. No seek, resampling or file output.
    length = 4 * int(stop - first)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", *source(path), "-map", "0:a:0",
           "-af", f"atrim=start_sample={first}:end_sample={stop}", "-c:a", "pcm_s16le",
           "-fs", str(length + 1), "-f", "s16le", "pipe:1"]
    pcm = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=600, env=media_environment())
    require(pcm.returncode == 0 and not pcm.stderr and len(pcm.stdout) == length,
            "mono window: incomplete or inconsistent PCM decode")
    left = right = summed = 0
    for x, y in struct.iter_unpack("<hh", pcm.stdout):
        left += x * x
        right += y * y
        summed += (x + y) ** 2
    require(left and right, "mono window: need nonzero energy on both sides in this interval")
    loss = 10 * math.log10(2 * (left + right) / summed) if summed else None
    return dict(state="mismatch" if loss is None or loss > float(limit) else "compatible",
                method="equal_weight_power_loss", start_s=float(start), end_s=float(end),
                start_sample=int(first), end_sample_exclusive=int(stop), samples_per_channel=length // 4,
                max_loss_db=float(limit), loss_db=loss, zero_fold=summed == 0)


def verify(path, filters, *, cadence=None, expect_stereo=False, mono_windows=None):
    info, doc = probe(path)
    if mono_windows:
        info["mono_window"] = mono_window(path, info, doc, mono_windows, filters)
    present = info["audio_present"]
    required = {"blackdetect"} | ({"silencedetect"} if present else set())
    measure_stereo = expect_stereo and present and info["channels"] == 2
    if measure_stereo:
        required |= {"aformat", "astats"}
    require(required <= filters, "missing FFmpeg filter(s)", missing=sorted(required - filters))
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", "-threads", "1",
           "-filter_threads", "1", "-noautorotate", *source(path),
           "-map", "0:v:0", "-vf", "setpts=PTS-STARTPTS,blackdetect=d=0.12:pix_th=0.10:pic_th=0.98"]
    enabled = "ebur128" in filters
    if present:
        chain = "asetpts=PTS-STARTPTS,silencedetect=noise=-50dB:d=0.20"
        if measure_stereo:
            chain += (",aformat=sample_fmts=dbl,astats=measure_perchannel=Peak_level:"
                      "measure_overall=Number_of_samples+Number_of_NaNs+Number_of_Infs")
        if enabled:
            chain += ",ebur128=framelog=verbose:peak=true"
        cmd.extend(["-map", "0:a:0", "-af", chain])
    try:
        p = run([*cmd, "-progress", "pipe:1", "-f", "null", "-"])
    except Hold as exc:
        # FFmpeg may abort vf#0:0 with EEXIST when container displaymatrix
        # collides with H.264 SEI display_orientation. FFmpeg 8 reports -17;
        # FFmpeg 9 on Windows reports the filter-thread error text instead.
        # Retry only the read-only null decode, without H.264 display_orientation
        # SEI; checked_display() still inspects the untouched source via ffprobe.
        diag = exc.report.get("diagnostic", "")
        sei_conflict = "error code: -17" in diag or re.search(
            r"(?m)^\[vf#0:0 @ [^\]\r\n]+\] Task finished with error: File exists\r?$", diag)
        if info["video_codec"] != "h264" or not sei_conflict:
            raise
        retry_cmd = [*cmd[:10], "-bsf:v", "h264_metadata=display_orientation=remove", *cmd[10:]]
        p = run([*retry_cmd, "-progress", "pipe:1", "-f", "null", "-"])
    frames = re.findall(r"(?m)^frame=\s*(\d+)", p.stdout)
    require(frames and int(frames[-1]) > 0 and "progress=end" in p.stdout,
            "no complete video decode")
    if expect_stereo:
        signal = info["stereo_signal"] = stereo_signal(p.stderr, info, doc)
        if measure_stereo:
            signal["frames_checked"] = scan_frames(path, "a:0", "frame=nb_samples,channels,channel_layout",
                                                   "stereo signal", stereo_frames, signal["samples_per_channel"])
    events = edges(p.stderr, info)
    warnings = [f"{e['kind']}_{side}" for e in events
                for side in ("start", "end") if e["at_" + side]]
    if present and info["audio_duration_s"] is None:
        warnings.append("audio_end_unknown")
    display = checked_display(info, int(frames[-1]))
    if display["state"] != "checked":
        warnings.append("display_transform_unverified")
    if cadence is not None:
        video = next(s for s in doc["streams"] if s["codec_type"] == "video")
        grid = info["cadence"] = scan_cadence(path, video, int(frames[-1]), cadence)
        if grid["last_duration_ticks"] != grid["last_interval_ticks"]:
            warnings.append("cadence_tail_rounding")
    return dict(info, frames=int(frames[-1]), display=display, intervals=events, review=warnings,
                loudness=loudness(p.stderr, present, enabled))


def compare(info, duration, dimensions, fps, audio, frames=None, display_size=None):
    failures = {}
    if duration is not None and abs(info["duration_s"] - duration) > 1 / info["fps"] + 0.001:
        failures["duration_s"] = duration
    if dimensions and (info["width"], info["height"]) != dimensions:
        failures["size"] = dimensions
    if display_size and info["display"]["dimensions"] != list(display_size):
        failures["display_size"] = display_size
    if fps and Fraction(info["fps_fraction"]) != Fraction(fps):
        failures["fps"] = str(fps)
    if audio is not None and info["audio_present"] != audio:
        failures["audio_present"] = audio
    if frames is not None and info["frames"] != frames:
        failures["frames"] = frames
    return failures


# No pixel-only shortcut. Compare stream placement, headers and decoder setup.
SIGNATURE = (
    "index codec_type codec_name codec_tag_string profile level extradata_hash time_base "
    "width height coded_width coded_height pix_fmt sample_aspect_ratio field_order has_b_frames "
    "color_range color_space color_transfer color_primaries chroma_location r_frame_rate "
    "avg_frame_rate nal_length_size channels channel_layout sample_rate sample_fmt initial_padding"
).split()
NORMALIZE_HINT = "use --normalize --canvas WIDTHxHEIGHT --fps RATE after reviewing the change"


def packet_check(info, doc):
    """Require contiguous constant-step packets and no edits, priming or clipped tails."""
    packets = ffprobe(info["path"], "-show_entries", "packet=stream_index,pts,dts,duration,flags")
    first_dts = []
    for stream in doc["streams"]:
        group = [p for p in packets.get("packets", []) if p.get("stream_index") == stream["index"]]
        video = stream["codec_type"] == "video"
        base = ratio(stream.get("time_base"))
        step = (1 / Fraction(info["fps_fraction"]) if video else
                Fraction(1024, int(stream["sample_rate"])))
        require(base and group and (step / base).denominator == 1,
                "unverified packet clock; " + NORMALIZE_HINT)
        ticks = int(step / base)
        start = group[0].get("dts")
        require(isinstance(start, int) and group[0].get("pts") == 0
                and "K" in group[0].get("flags", "") and (video or start == 0),
                "non-keyframe start or audio priming; " + NORMALIZE_HINT)
        order = range(0, len(group) * ticks, ticks)
        require(all(p.get("dts") == start + t and p.get("duration") == ticks
                    and isinstance(p.get("pts"), int) and "flags" in p
                    and not set("CD").intersection(p["flags"]) and not p.get("side_data_list")
                    for p, t in zip(group, order))
                and sorted(p["pts"] for p in group) == list(order)
                and abs(float(len(group) * step) - info["duration_s"]) < 0.00001,
                "packet gap, edit, variable timing or partial frame; " + NORMALIZE_HINT)
        first_dts.append(start)
        if video:
            frames = len(group)
    return first_dts, frames


def compatible(clips):
    initial, dts, frames = None, None, 0
    for info, doc in clips:
        streams = doc["streams"]
        require(all(s.get("codec_name") in ("h264", "aac") and s.get("extradata_hash")
                    and s.get("time_base") and s.get("profile") for s in streams)
                and all(s.get("channel_layout") and ratio(s.get("sample_rate"))
                        for s in streams if s["codec_type"] == "audio")
                and ratio(info["nominal_fps"]) == Fraction(info["fps_fraction"])
                and info["container_duration_s"] is not None
                and abs(info["duration_s"] - info["container_duration_s"]) < 0.00001,
                "need constant-rate H.264 with complete headers and optional AAC; " + NORMALIZE_HINT)
        signature = [{k: s.get(k) for k in SIGNATURE} for s in streams]
        if initial is None:
            initial = signature
        require(initial == signature, "stream layout or codec configuration differs; " + NORMALIZE_HINT)
        current, count = packet_check(info, doc)
        require(dts is None or current == dts, "decoder delay differs; " + NORMALIZE_HINT)
        dts, frames = current, frames + count
    return frames


def manifest(paths):
    # Only our own file directives, never a supplied playlist. Prefix file: for drive letters.
    lines = ["ffconcat version 1.0"]
    for path in paths:
        value = path.as_posix()
        require(not any(c in value for c in "\r\n\x00"), "multiline path")
        lines.append("file 'file:" + value.replace("'", "'\\''") + "'")
    return "\n".join(lines) + "\n"


def read_lut(names, pins):
    # Accept only the Framecraft v1 narrow SDR format (including 65³ inputs). Freeze these exact
    # bytes for the render; never interpolate user paths into a filtergraph.
    require(len(names) == 1 and (not pins or len(pins) == 1), "supply one global LUT and at most one digest")
    path = local(names[0], lut=True)
    with path.open("rb") as f:
        payload = f.read(MAX_LUT_BYTES + 1)
    require(len(payload) <= MAX_LUT_BYTES, f"LUT exceeds {MAX_LUT_BYTES} bytes")
    digest = hashlib.sha256(payload).hexdigest()
    require(not pins or pins[0] == digest, "LUT differs from approved SHA-256", actual=digest)
    rows = payload.decode("utf-8").split("\n")
    require(len(rows) >= 6 and rows[-1] == ""
            and rows[0] == "# Framecraft v1 BT709 RGB full"
            and rows[2] in ("LUT_3D_SIZE 17", "LUT_3D_SIZE 33", "LUT_3D_SIZE 65")
            and rows[3:5] == ["DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"],
            "expected a Framecraft v1 full-range BT.709 RGB cube in UTF-8/LF")
    title = re.fullmatch(r'TITLE "([a-z][a-z0-9_-]{0,63}) (0\.[0-9]{3}|1\.000)"', rows[1])
    size = int(rows[2].split()[-1])
    require(title and len(rows) == size ** 3 + 6, "invalid LUT title or sample count")
    unit = r"(?:0\.[0-9]{9}|1\.000000000)"
    triple = re.compile(f"{unit} {unit} {unit}")
    require(rows[5] == "0.000000000 0.000000000 0.000000000"
            and rows[-2] == "1.000000000 1.000000000 1.000000000", "LUT must preserve black and white")
    grid, bypass = [], title[2] == "0.000"
    for i, row in enumerate(rows[5:-1]):
        require(triple.fullmatch(row), "invalid or out-of-range LUT sample", sample=i)
        value = row.split()  # fixed-width nonnegative values sort numerically
        for channel, step in enumerate((1, size, size ** 2)):
            if bypass:
                require(value[channel] == f"{((i // step) % size) / (size - 1):.9f}",
                        "strength zero requires an identity LUT", sample=i)
            if (i // step) % size:
                require(all(x <= y for x, y in zip(grid[i - step], value)),
                        "nonmonotone LUT sample", sample=i)
        grid.append(value)
    return payload, dict(card=title[1], strength=title[2], size=size, sha256=digest, bypass=bypass,
                         domain="BT709 RGB full", interpolation="tetrahedral", scope="all_clips")


BT709 = dict(pix_fmt="yuv420p", color_range="tv", color_space="bt709",
             color_primaries="bt709", color_transfer="bt709")


def color_rows(rows, tags, expected):
    fields = sorted(f"{k}={v}" for k, v in tags.items())
    count = 0
    for count, row in enumerate(rows, 1):
        require(count <= expected and sorted(row.rstrip("\r\n|").split("|")) == fields,
                "missing or changing frame color evidence", frame=count)
    require(count == expected, "color and display frame counts differ")
    return count


def checked_color(path, video, frames):
    tags = {k: video.get(k) for k in BT709}
    profile = (tags["color_space"], tags["color_primaries"], tags["color_transfer"])
    require(profile in {("bt709", "bt709", "bt709"), ("bt709", "bt709", "iec61966-2-1"),
                        ("smpte170m", "smpte170m", "smpte170m"), ("bt470bg", "bt470bg", "bt470bg")}
            and tags["color_range"] in ("tv", "pc")
            and (tags["pix_fmt"] == "yuv420p" or (tags["pix_fmt"] == "yuvj420p" and tags["color_range"] == "pc")),
            "unknown or unsupported SDR color tags; verify source, do not just retag", tags=tags)
    scan_frames(path, "v:0", "frame=" + ",".join(tags), "color", color_rows, tags, frames)
    return tags


def color_chain(tags, lut):
    # Convert range, matrix, primaries AND transfer before the creative look.
    # No implicit RGB matrix inference from clip dimensions (notably SD clips).
    chain = (f"colorspace=ispace={tags['color_space']}:iprimaries={tags['color_primaries']}:"
             f"itrc={tags['color_transfer']}:irange={tags['color_range']}:all=bt709:range=tv:fast=0")
    if not lut:
        return chain + ":format=yuv420p,"
    return (chain + ":format=yuv420p10,"
            "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=gbrp16le,"
            "lut3d=file=look.cube:interp=tetrahedral,"
            "scale=in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p,")


def clip_color_chain(info, index, lut):
    conversion = color_chain(info["source_color"], lut)
    w, h = info["width"], info["height"]
    if info["display"]["rotation_ccw"]:
        w, h = h, w  # Conversion follows the approved quarter-turn.
    right, bottom = w % 2, h % 2
    if not (right or bottom):
        return conversion
    # colorspace needs even dimensions; padding subsampled 4:2:0 directly
    # can overwrite the last column. U/V already cover the rounded-up extent.
    # Extend just Y, then discard only that extension before fitting the canvas.
    return (f"extractplanes=y+u+v[y{index}][cb{index}][cr{index}];"
            f"[y{index}]pad={w+right}:{h+bottom}:0:0,fillborders=right={right}:bottom={bottom}:mode=smear[ext{index}];"
            f"[ext{index}][cb{index}][cr{index}]mergeplanes=format=yuv420p:map1s=1:map2s=2,"
            f"{conversion}crop={w}:{h}:0:0:exact=1,")


def track_duration(stream, seconds, clip=None):
    """Prefer stream ticks; ffprobe's decimal duration is rounded to microseconds."""
    reported = Fraction(str(seconds))
    base, ticks = ratio(stream.get("time_base")), stream.get("duration_ts")
    if not base or type(ticks) is not int:
        return reported
    exact = ticks * base
    require(0 < exact and abs(exact - reported) <= Fraction(1, 1000000),
            f"{stream['codec_type']} clock conflicts with duration; review input", clip=clip)
    return exact


def audio_tail_matches(info, streams, clip=None):
    # Compare on the two clocks, not binary floats: 1.0 - 0.95 > 0.05.
    if info["audio_duration_s"] is None or info["duration_source"] != "video":
        return False
    tracks = {s["codec_type"]: s for s in streams}
    video = track_duration(tracks["video"], info["duration_s"], clip)
    audio = track_duration(tracks["audio"], info["audio_duration_s"], clip)
    return abs(audio - video) <= Fraction(1, 20)


def normalized_inputs(clips, canvas, fps, audio, lufs, *, bt709=False, lut=False):
    w, h = canvas
    graph, inputs, labels, total = [], [], [], 0
    for i, (info, doc) in enumerate(clips):
        turn = info["display"]["rotation_ccw"]
        transform = ""
        if turn:
            inputs.append("-noautorotate")
            direction = "cclock" if turn == 90 else "clock"
            transform = f"sidedata=mode=delete:type=DISPLAYMATRIX,transpose={direction},"
        inputs.extend(source(info["path"]))
        # FFprobe rounds duration text to microseconds. That can put a
        # half-frame tie just below the fps filter's round-nearest boundary.
        video = next(s for s in doc["streams"] if s["codec_type"] == "video")
        duration = track_duration(video, info["duration_s"], i + 1)
        require(duration <= 600, "video longer than 600s; review input", clip=i + 1)
        count = int(duration * fps + Fraction(1, 2))
        require(count, "clip shorter than the requested output frame")
        total += count
        conversion = clip_color_chain(info, i, lut) if bt709 else ""
        graph.append(f"[{i}:v:0]{transform}setpts=PTS-STARTPTS,fps={fps},{conversion}"
                     f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                     f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v{i}]")
        labels.append(f"[v{i}]")
        if audio:
            chain = (f"[{i}:a:0]asetpts=PTS-STARTPTS,aresample=48000,"
                     "aformat=sample_fmts=fltp:channel_layouts=stereo,apad"
                     if info["audio_present"] else "anullsrc=r=48000:cl=stereo")
            samples = round(48000 * count / fps)
            graph.append(f"{chain},atrim=end_sample={samples}[a{i}]")
            labels.append(f"[a{i}]")
    ending = f"concat=n={len(clips)}:v=1:a={int(audio)}[v]"
    if audio:
        ending += f"[mix];[mix]loudnorm=I={lufs}:TP=-2:LRA=11,aresample=48000[a]" if lufs else "[a]"
    graph.append("".join(labels) + ending)
    cmd = [*inputs, "-filter_complex", ";".join(graph), "-map", "[v]", "-c:v", "libx264",
           "-crf", "18", "-r", str(fps)]
    if bt709:
        cmd.extend(["-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-pix_fmt", "yuv420p"])
    if audio:
        cmd.extend(["-map", "[a]", "-c:a", "aac", "-ar", "48000", "-b:a", "192k"])
    return cmd, total


def plan(args, clips, filters, *, apply_lut=False):
    infos = [c[0] for c in clips]
    audio = any(i["audio_present"] for i in infos)
    missing = [n for n, i in enumerate(infos, 1) if not i["audio_present"]]
    require(not audio or not missing or (args.normalize and args.fill_silence),
            "mixed audio presence: authorize --fill-silence and " + NORMALIZE_HINT,
            missing_audio_clips=missing)
    require(not args.fill_silence or (audio and missing), "--fill-silence is only for mixed audio")
    require(not args.lufs or audio, "no audio to normalize")
    required = {"blackdetect"} | ({"silencedetect"} if audio else set())
    if args.bt709:
        required |= {"colorspace", "scale", "format"}
        if any(i["width"] % 2 or i["height"] % 2 for i in infos):
            required |= {"extractplanes", "pad", "fillborders", "mergeplanes", "crop"}
    if apply_lut:
        required.add("lut3d")
    if args.bake_rotation:
        require(args.normalize, "--bake-rotation requires --normalize, --canvas and --fps")
        required |= {"sidedata", "transpose"}
    if args.lufs:
        required |= {"ebur128", "loudnorm"}
    require(required <= filters, "missing FFmpeg filter(s)", missing=sorted(required - filters))
    scanned = {}
    for index, (info, doc) in enumerate(clips, 1):
        require("mov" in doc["format"]["format_name"].split(",")
                and len(doc["streams"]) == 1 + int(info["audio_present"]) and not doc.get("chapters"),
                "concat supports MOV/MP4 picture and optional audio only; review extra tracks/chapters")
        require(info["duration_source"] == "video" and info["video_start_s"] == 0
                and info["duration_s"] <= 600 and all(not s.get("side_data_list") for s in doc["streams"]
                                                     if s["codec_type"] == "audio"),
                "need zero-based video up to 600s without audio side data")
        if info["path"] not in scanned:
            video = next(s for s in doc["streams"] if s["codec_type"] == "video")
            scanned[info["path"]] = checked_display(info, number(video.get("nb_frames")), 600 * 120)
        display = info["display"] = scanned[info["path"]]
        require(display["state"] == "checked" and (not args.bake_rotation or display["dimensions"]),
                "unverified display transform, mixed frame data or non-square pixels; review source", clip=index)
        require(not display["rotation_ccw"] or args.bake_rotation,
                "review rotation before --bake-rotation; " + NORMALIZE_HINT, clip=index)
        if info["audio_present"]:
            require(info["audio_start_s"] == 0 and audio_tail_matches(info, doc["streams"], index),
                    "audio offset, unknown duration or tail discrepancy >50 ms; review sync first", clip=index)
    require(not args.bake_rotation or any(i["display"]["rotation_ccw"] for i in infos),
            "--bake-rotation needs at least one confirmed quarter-turn")
    script = None
    if args.normalize:
        require(args.canvas and args.fps and all(16 <= x <= 8192 and x % 2 == 0 for x in args.canvas),
                "--normalize requires an even --canvas (16..8192) and --fps")
        colors, checked = set(), {}
        for info, doc in clips:
            v = next(s for s in doc["streams"] if s["codec_type"] == "video")
            require(v.get("sample_aspect_ratio") in (None, "1:1") and (args.bt709 or v.get("pix_fmt") == "yuv420p")
                    and v.get("field_order") in ("progressive", None)
                    and v.get("color_transfer") not in ("smpte2084", "arib-std-b67")
                    and (not info["audio_present"] or info["channels"] in (1, 2)),
                    "normalize only progressive square-pixel SDR yuv420p and mono/stereo")
            if args.bt709:
                path = info["path"]
                if path not in checked:
                    checked[path] = checked_color(path, v, info["display"]["frames_checked"])
                info["source_color"] = checked[path]
            else:
                colors.add(tuple(v.get(k) for k in ("color_range", "color_space", "color_transfer", "color_primaries")))
        require(len(colors) <= 1, "different color tags; decide color management first")
        encoders = {"libx264"} | ({"aac"} if audio else set())
        require(encoders <= capabilities("-encoders"), "missing libx264 or AAC encoder")
        canvas, fps = args.canvas, args.fps
        body, frames = normalized_inputs(clips, canvas, fps, audio, args.lufs, bt709=args.bt709, lut=apply_lut)
    else:
        require(not (args.lufs or args.canvas or args.fps), NORMALIZE_HINT)
        frames = compatible(clips)
        canvas, fps = (infos[0]["width"], infos[0]["height"]), Fraction(infos[0]["fps_fraction"])
        script = manifest([Path(i["path"]) for i in infos])
        body = ["-protocol_whitelist", "file", "-format_whitelist", "concat,mov",
                "-f", "concat", "-safe", "0", "-i", "<LIST>", "-map", "0", "-c", "copy"]
    argv = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n", "-xerror",
            *body, "-map_metadata", "-1", "-map_chapters", "-1", "<STAGED_MP4>"]
    expected = dict(duration=float(frames / fps), dimensions=canvas, fps=str(fps), audio=audio, frames=frames)
    if args.bake_rotation:
        expected["display_size"] = canvas
    return dict(mode="normalize" if args.normalize else "stream_copy", argv=argv, ffconcat=script,
                inputs=infos, expected=expected, silent_fill_clips=missing if audio else [],
                loudness_target=f"single-pass loudnorm, {args.lufs} LUFS (rough cut only)" if args.lufs else None)


def publish_new_file(staged, dest):
    """Create-only publication; never replace an existing file or symlink."""
    try:
        os.link(staged, dest)
        return
    except FileExistsError as exc:
        raise Hold("destination occupied; no overwrite", detail=str(exc))
    except OSError as exc:
        if os.path.lexists(dest):
            raise Hold("destination occupied; no overwrite", detail=str(exc))
        # Some restricted sandboxes and filesystems deny hard links (EPERM/EACCES
        # or Windows winerror 1/5/50/1142). Fall back only to create-only open.
    flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    try:
        fd = os.open(dest, flags, 0o644)
    except FileExistsError as exc:
        raise Hold("destination occupied; no overwrite", detail=str(exc))
    try:
        with os.fdopen(fd, "wb") as output, staged.open("rb") as source:
            shutil.copyfileobj(source, output, 1024 * 1024)
    except BaseException:
        try:
            os.unlink(dest)
        except OSError:
            pass
        raise


def concat(args, filters):
    dest = local(args.output, output=True)
    require(not args.bt709 or args.normalize, "--bt709 requires --normalize, --canvas and --fps")
    require(not args.lut or args.bt709, "--lut requires explicit --bt709")
    require(not args.lut_sha256 or args.lut, "--lut-sha256 requires --lut")
    require(not (args.execute and args.lut) or args.lut_sha256,
            "--execute with --lut requires --lut-sha256 from the approved preview")
    payload, look = read_lut(args.lut, args.lut_sha256) if args.lut else (None, None)
    require(bool(args.inputs) != (args.manifest is not None), "use positional clips or --manifest, not both")
    file = local(args.manifest, listing=True) if args.manifest is not None else None
    names = json.loads(file.read_text(encoding="utf-8-sig")) if file else args.inputs
    require(isinstance(names, list) and 2 <= len(names) <= 32 and all(isinstance(n, str) for n in names),
            "supply 2..32 local paths as a JSON string array or positional clips")
    paths = [local(n, base=file.parent if file else None) for n in names]
    require(dest not in paths, "destination would be an input")
    apply_lut = look is not None and not look["bypass"]
    result = plan(args, [probe(p) for p in paths], filters, apply_lut=apply_lut)
    if args.bt709:
        result["color"] = dict(target=BT709, lut=look)
    result.update(output=str(dest), input_manifest=str(file) if file else None, dry_run=not args.execute)
    if not args.execute:
        return dict(result, status="dry_run")
    if args.lufs:
        # Avoid applying undefined gain to gated or silent material. Per-source
        # levels are not a prediction of the final mix; measure the encode too.
        meters = [verify(path, filters)["loudness"] for path in dict.fromkeys(paths)]
        require(any(m["state"] == "measured" for m in meters),
                "no source has a measurable integrated level; omit --lufs or review audio",
                input_loudness=meters)
        result["input_loudness"] = meters
    # Stage on the same filesystem, close the UTF-8 LF list before FFmpeg opens it.
    with tempfile.TemporaryDirectory(prefix="roughcut-", dir=dest.parent) as work:
        staged, listing = Path(work) / "render.mp4", Path(work) / "inputs.ffconcat"
        if result["ffconcat"]:
            listing.write_bytes(result["ffconcat"].encode("utf-8"))
        mapping = {"<LIST>": str(listing), "<STAGED_MP4>": str(staged)}
        argv = [mapping.get(token, token) for token in result["argv"]]
        if apply_lut:
            (Path(work) / "look.cube").write_bytes(payload)
            run(argv, cwd=work)
        else:
            run(argv)
        checked = verify(staged, filters)
        checked.pop("path")
        failed = compare(checked, **result["expected"])
        if args.bt709 or checked["audio_present"]:
            streams = ffprobe(staged, "-show_streams")["streams"]
        if args.bt709:
            video = next(s for s in streams if s["codec_type"] == "video")
            checked["color"] = checked_color(staged, video, checked["frames"])
            if checked["color"] != BT709:
                failed["color"] = BT709
        if checked["display"]["rotation_ccw"] != 0:
            failed["display_transform"] = "no remaining rotation on any frame"
        if checked["audio_present"] and not audio_tail_matches(checked, streams):
            failed["audio_duration"] = "within 50 ms of video"
        if args.lufs:
            meter = checked["loudness"]
            value, peak = meter["integrated_lufs"], meter["true_peak_dbtp"]
            if value is None or abs(value - args.lufs) > 1 or peak is None or peak > -1:
                failed["loudness"] = f"{args.lufs} ±1 LUFS and <= -1 dBTP after encoding"
        require(not failed, "postcheck failed; output not published", expected=failed, measured=checked)
        publish_new_file(staged, dest)
        return dict(result, status="written", postcheck=checked)


def self_test():
    # No binaries or media needed. Media integration tests live in the source checkout.
    log = ("[blackdetect @ 1] black_start:0 black_end:0.96 black_duration:0.96\n"
           "[silencedetect @ 2] silence_start: 0\n[silencedetect @ 2] silence_end: 1.0 | silence_duration: 1\n"
           "Summary:\n  Integrated loudness:\n    I: -20.1 LUFS\n  True peak:\n    Peak: -6.1 dBFS")
    info = dict(duration_s=1, fps=25, fps_fraction="25", audio_present=True,
                audio_duration_s=1, width=320, height=180, frames=25)
    events = edges(log, info)
    checks = [
        len(events) == 2 and all(e["at_start"] and e["at_end"] for e in events),
        loudness(log, True, True)["integrated_lufs"] == -20.1,
        loudness(log, False, True)["state"] == "no_audio",
        loudness("", True, False)["state"] == "filter_unavailable",
        loudness(log.replace("-20.1", "-70.0"), True, True)["integrated_lufs"] is None,
        rate("30000/1001") == Fraction(30000, 1001) and number("nan") is None,
        not compare(info, 1, (320, 180), 25, True, 25),
        len(compare(info, 2, (180, 320), 24, False, 24)) == 5,
        "a'\\''b.mp4" in manifest([Path("a'b.mp4")]),
        parse_capabilities("-filters", "Filters:\n  T.. = Timeline support\n  A = Audio input/output\n"
                           "  ------\n TSC acompressor       A->A       Compress\n"
                           " ..S blackdetect        V->V       Detect\n") == {"acompressor", "blackdetect"},
        parse_capabilities("-filters", "Filters:\n  .S. = Slice threading\n  | = Source or sink filter\n"
                           "  ------\n TS aap               AA->A      Projection\n"
                           " .. blackdetect       V->V       Detect\n") == {"aap", "blackdetect"},
        parse_capabilities("-encoders", "Encoders:\n  V..... = Video\n  A..... = Audio\n  ------\n"
                           " V....D libx264              H.264\n A....D aac                  AAC\n")
        == {"libx264", "aac"},
    ]
    try:
        manifest([Path("a\nb.mp4")])
    except Hold:
        checks.append(True)
    try:
        parse_capabilities("-formats", "Formats:\n")
    except ValueError:
        checks.append(True)
    require(len(checks) == 14 and all(checks), "standard-library self-test failed")
    missing = [t for t in ("ffmpeg", "ffprobe") if not shutil.which(t)]
    return dict(status="pass", logic_checks=len(checks), missing=missing,
                media="unavailable" if missing else "not_run: logic only, use verify for media")


def cli(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--self-test", action="store_true", help="offline logic only; no binaries needed")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("probe", allow_abbrev=False, help="read stream facts").add_argument("input")
    parser = sub.add_parser("verify", allow_abbrev=False, help="decode, check edges and measure")
    parser.add_argument("input")
    parser.add_argument("--expect-duration", type=seconds, metavar="SECONDS")
    parser.add_argument("--expect-size", type=size, metavar="WIDTHxHEIGHT")
    parser.add_argument("--expect-display-size", type=size, metavar="WIDTHxHEIGHT",
                        help="check square-pixel dimensions after a verified stream rotation")
    parser.add_argument("--expect-fps", type=rate, help="compare average fps only (avg_frame_rate)")
    parser.add_argument("--expect-cadence", type=rate, metavar="RATE",
                        help="check decoded presentation times against a regular fps grid, e.g. 30000/1001")
    parser.add_argument("--expect-audio", choices=["present", "absent"])
    parser.add_argument("--expect-stereo-signal", action="store_true",
                        help=f"require stereo with a sample peak above {STEREO_THRESHOLD_DBFS} dBFS on each side")
    parser.add_argument("--expect-mono-window", nargs=3, action="append", metavar=("START", "END", "MAX_LOSS_DB"),
                        help="one stereo PCM16LE MOV interval [START, END) in seconds; equal-weight fold loss cap")
    join = sub.add_parser("concat", help="preview ordered cuts; never overwrite", allow_abbrev=False)
    join.add_argument("inputs", nargs="*", help="ordered clips instead of --manifest")
    join.add_argument("--manifest", help="UTF-8 .json path array, relative to its containing folder")
    join.add_argument("-o", "--output", required=True, help="new local .mp4")
    join.add_argument("--normalize", action="store_true", help="allow re-encode, fit and pad; needs canvas + fps")
    join.add_argument("--bt709", action="store_true", help="convert supported tagged SDR clips to limited BT.709")
    join.add_argument("--lut", action="append", metavar="LOOK.cube",
                      help="one Framecraft full-range BT.709 RGB LUT for all clips; requires --bt709")
    join.add_argument("--lut-sha256", action="append", metavar="HASH",
                      help="pin the approved LUT bytes; required with --lut --execute")
    join.add_argument("--bake-rotation", action="store_true",
                      help="allow --normalize to turn verified +/-90 degree pictures into upright pixels")
    join.add_argument("--canvas", type=size, metavar="WIDTHxHEIGHT")
    join.add_argument("--fps", type=rate, help="e.g. 25 or 30000/1001")
    join.add_argument("--fill-silence", action="store_true", help="allow silent inserts at missing audio tracks")
    join.add_argument("--lufs", type=int, choices=[-14, -16, -23], help="explicit rough-cut target; requires --normalize")
    mode = join.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="probe and return argv only (default)")
    mode.add_argument("--execute", action="store_true", help="stage, verify and publish a new file")
    args = p.parse_args(argv)
    if args.self_test and not args.command:
        return self_test()
    if args.self_test or not args.command:
        p.error("choose --self-test or one command")
    versions = preflight(("ffprobe",) if args.command == "probe" else ("ffprobe", "ffmpeg"))
    if args.command == "probe":
        report, _ = probe(local(args.input))
        report["status"] = "probed"
    elif args.command == "verify":
        require(not (args.expect_stereo_signal and args.expect_audio == "absent"),
                "--expect-stereo-signal conflicts with --expect-audio absent")
        require(not (args.expect_mono_window and args.expect_audio == "absent"),
                "--expect-mono-window conflicts with --expect-audio absent")
        report = verify(local(args.input), capabilities("-filters"), cadence=args.expect_cadence,
                        expect_stereo=args.expect_stereo_signal, mono_windows=args.expect_mono_window)
        require(not args.expect_display_size or report["display"]["dimensions"],
                "display size unverified; review matrix, frame geometry and square pixels",
                display=report["display"])
        expected_audio = {"present": True, "absent": False, None: None}[args.expect_audio]
        failed = compare(report, args.expect_duration, args.expect_size, args.expect_fps, expected_audio,
                         display_size=args.expect_display_size)
        if args.expect_cadence and report["cadence"]["state"] == "mismatch":
            failed["cadence"] = str(args.expect_cadence)
        if args.expect_stereo_signal and report["stereo_signal"]["state"] == "mismatch":
            failed["stereo_signal"] = f"stereo, each side above {STEREO_THRESHOLD_DBFS} dBFS"
        if args.expect_mono_window and report["mono_window"]["state"] == "mismatch":
            failed["mono_window"] = dict(max_loss_db=report["mono_window"]["max_loss_db"])
        report.update(status="mismatch" if failed else ("review" if report["review"] else "measured"),
                      unmet_expectations=failed)
    else:
        report = concat(args, capabilities("-filters"))
    return dict(report, versions=versions)


if __name__ == "__main__":
    try:
        data = cli()
    except Hold as err:
        data = err.report
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as err:
        data = dict(status="hold", reason=str(err))
    sys.stdout.buffer.write((json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)
                             + "\n").encode("utf-8", errors="backslashreplace"))
    sys.exit({"mismatch": 1, "hold": 2}.get(data["status"], 0))
