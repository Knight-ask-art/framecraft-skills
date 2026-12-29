#!/usr/bin/env python3
"""Export approved editing handoff text only. No media reads, writes or transcription."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

MAX_INPUT_BYTES = 1_000_000
MAX_MS = 24 * 60 * 60 * 1000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def string(value, name, *, multiline=False):
    require(isinstance(value, str) and value.strip(), f"{name}: expected nonempty text")
    require(not any((ord(c) < 32 and not (multiline and c == "\n")) or 0xD800 <= ord(c) <= 0xDFFF for c in value),
            f"{name}: control character")
    return value


def optional_text(row, key):
    value = row.get(key, "")
    if value == "":
        return ""
    return string(value, key, multiline=True)


def tick(value, name):
    # Integer milliseconds are unambiguous and avoid float rounding, including bool/NaN.
    require(type(value) is int and 0 <= value <= MAX_MS,
            f"{name}: expected integer milliseconds within 24 hours")
    return value


def keys(item, allowed, name):
    require(isinstance(item, dict) and not set(item) - set(allowed), f"{name}: unknown fields or not an object")


def span(item, name, start="in_ms", end="out_ms"):
    require(isinstance(item, dict), f"{name}: expected object")
    a, b = tick(item.get(start), name + "." + start), tick(item.get(end), name + "." + end)
    require(a < b, f"{name}: end must exceed start")
    return a, b


def rows(doc, name):
    value = doc.get(name, [])
    require(isinstance(value, list), f"{name}: expected array")
    return value


def tc(ms, separator=","):
    seconds, milli = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}{separator}{milli:03}"


def disjoint(items, name):
    intervals = sorted(items)
    require(all(left[1] <= right[0] for left, right in zip(intervals, intervals[1:])),
            f"{name}: overlapping intervals")


def intersects(a, b):
    return a[0] < b[1] and b[0] < a[1]


def local_label(value):
    value = string(value, "source")
    require(not value.replace("\\", "/").startswith("//") and "://" not in value
            and not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value[2:] if re.match(r"^[A-Za-z]:[/\\]", value) else value),
            "source: use an explicitly local path or asset label, not protocol/network path")
    # The value is an opaque editor reference, never opened or interpreted by this script.
    return value


def validate(doc, want_srt):
    require(isinstance(doc, dict) and doc.get("schema") == "framecraft.edit-handoff/1"
            and doc.get("approved") is True, "expected approved framecraft.edit-handoff/1")
    keys(doc, ("schema", "approved", "duration_ms", "no_bgm", "clips", "dialogue", "audio_cues", "silent_windows", "subtitles"), "manifest")
    duration = tick(doc.get("duration_ms"), "duration_ms")
    require(duration > 0, "duration must be positive")
    no_bgm = doc.get("no_bgm", False)
    require(type(no_bgm) is bool, "no_bgm must be boolean")
    silence, resume_notes = [], []
    for row in rows(doc, "silent_windows"):
        keys(row, ("in_ms", "out_ms", "resume"), "silent window")
        silence.append(span(row, "silent window"))
        resume_notes.append(optional_text(row, "resume"))
    require(all(b <= duration for _, b in silence), "silent window outside timeline")
    disjoint(silence, "silent windows")
    ids, cuts, intervals = set(), [], []
    for row in rows(doc, "clips"):
        keys(row, ("shot_id", "source", "source_in_ms", "source_out_ms", "timeline_in_ms", "timeline_out_ms"), "clip")
        a, b = span(row, "clip", "timeline_in_ms", "timeline_out_ms")
        c, d = span(row, "clip", "source_in_ms", "source_out_ms")
        shot = string(row.get("shot_id"), "shot_id")
        require(shot == shot.strip() and shot.casefold() not in ids, "duplicate or whitespace shot_id")
        ids.add(shot.casefold())
        require(b <= duration and b-a == d-c, "clip outside timeline or source length differs; retimes need editor handoff outside this exporter")
        cuts.append([shot, local_label(row.get("source")), c, d, a, b])
        intervals.append((a, b))
    require(cuts, "at least one clip required")
    disjoint(intervals, "picture timeline")
    dialogue, audio, subtitles, subtitle_intervals = [], [], [], []
    for row in rows(doc, "dialogue"):
        keys(row, ("in_ms", "out_ms", "kind", "speaker", "text", "voice_ref", "sync_note"), "dialogue")
        a, b = span(row, "dialogue")
        require(b <= duration and not any(intersects((a,b), s) for s in silence),
                "dialogue outside timeline or overlaps full silence")
        kind = row.get("kind")
        require(kind in ("on_camera", "OS", "VO"), "dialogue.kind must be on_camera/OS/VO")
        dialogue.append([a,b,kind,string(row.get("speaker"), "speaker"),
                         string(row.get("text"), "dialogue.text", multiline=True),
                         optional_text(row, "voice_ref"), optional_text(row, "sync_note")])
    for row in rows(doc, "audio_cues"):
        keys(row, ("in_ms", "out_ms", "kind", "track", "source", "note"), "audio cue")
        a, b = span(row, "audio cue")
        kind = row.get("kind")
        require(kind in ("BGM", "ambience", "foley", "sfx", "mix_note"), "unknown audio cue kind")
        require(b <= duration and not (kind == "BGM" and no_bgm)
                and (kind == "mix_note" or not any(intersects((a,b),s) for s in silence)),
                "audio cue conflicts with timeline, no_bgm or full silence")
        audio.append([a,b,kind,optional_text(row, "track"),
                      local_label(row["source"]) if "source" in row else "",
                      string(row.get("note"), "audio.note", multiline=True)])
    # Full-silence intervals are also explicit editing instructions in the audio sheet.
    for (a,b), resume in zip(silence, resume_notes):
        note = "全静音：全部声轨、尾响和底声切净。"
        if b < duration:
            note += "恢复首声：" + (resume or "待核")
        audio.append([a,b,"full_silence","","",note])
    if no_bgm:
        audio.append([0,duration,"no_bgm","","","全片无配乐；其余获准声源按各自 cue 处理。"])
    if want_srt:
        for row in rows(doc, "subtitles"):
            keys(row, ("in_ms", "out_ms", "text", "verified"), "subtitle")
            a,b = span(row, "subtitle")
            require(b <= duration, "subtitle outside timeline")
            require(row.get("verified") is True, "subtitle timing/text must be verified")
            t = string(row.get("text"), "subtitle.text", multiline=True)
            require(all(line.strip() for line in t.split("\n")) and "-->" not in t,
                    "subtitle text may not contain empty lines or timecode delimiters")
            subtitles.append((a,b,t))
            subtitle_intervals.append((a,b))
        require(subtitles, "--srt requires verified subtitles")
        disjoint(subtitle_intervals, "subtitles")
    return sorted(cuts, key=lambda r:r[4]), sorted(dialogue), sorted(audio), sorted(subtitles)


def safe_cell(value):
    # Avoid formula execution if an editor opens the CSV in spreadsheet software.
    return "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value


def write_csv(path, header, data):
    with path.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows([safe_cell(cell) for cell in row] for row in data)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("nonfinite JSON number")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path, help="new directory; never overwrite")
    parser.add_argument("--srt", action="store_true", help="export separately verified subtitle rows")
    args = parser.parse_args()
    try:
        with args.manifest.open("rb") as handle:
            payload = handle.read(MAX_INPUT_BYTES + 1)
        require(len(payload) <= MAX_INPUT_BYTES, "manifest exceeds 1 MB")
        cuts, dialogue, audio, subtitles = validate(json.loads(payload.decode("utf-8-sig"), object_pairs_hook=unique_object,
                                                        parse_constant=reject_constant), args.srt)
        # Validate first. Exclusive mkdir prevents reuse of an existing directory or symlink.
        args.output_dir.mkdir()
        write_csv(args.output_dir / "timeline.csv",
                  ["shot_id","source","source_in_ms","source_out_ms","timeline_in_ms","timeline_out_ms"], cuts)
        write_csv(args.output_dir / "dialogue.csv", ["in_ms","out_ms","kind","speaker","text","voice_ref","sync_note"], dialogue)
        write_csv(args.output_dir / "audio_cues.csv", ["in_ms","out_ms","kind","track","source","note"], audio)
        if args.srt:
            with (args.output_dir / "subtitles.srt").open("x", encoding="utf-8", newline="\n") as handle:
                for n, (a,b,t) in enumerate(subtitles, 1):
                    handle.write(f"{n}\n{tc(a)} --> {tc(b)}\n{t}\n\n")
        print("Edit handoff text written; no media or native NLE project exported.")
        return 0
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        parser.exit(2, f"Blocked: {exc}\n")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
