#!/usr/bin/env python3
"""Compile a validated generation spec into model-targeted deliverables (t2v, i2v, flf2v)."""

from __future__ import annotations

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse
import hashlib
import json
import os
import posixpath
import re
import shutil
import tempfile
from dataclasses import dataclass
from decimal import Decimal
from math import gcd
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from validate_spec import GENERATION_MODES, is_safe_id, validate


TARGETS = ("generic", "seedance", "minimax", "h3", "veo", "kling", "wan", "sora")
MODES = tuple(sorted(GENERATION_MODES))
_IMAGE_SUFFIX = r"\.(?:jpe?g|png|webp|bmp|tiff?|gif)"
_WINDOWS_ROOT = re.compile(r"^(?:[a-z]:[/\\]|[/\\]{2}|\\)", re.I)
_URI_ROOT = r"file://(?:(?:localhost)?/(?:[a-z]:/)?)?"
_ROOT = rf"(?:{_URI_ROOT}|[a-z]:[/\\]|[/\\]{{2}}|(?:\.{{1,2}}|~[\w.-]*)?[/\\])"
_NAME = r"[^/\s\\`“”‘’\"'<>（），。；！？、()\[\]{}【】,;:：=|]+"
_PATH_CHAR = r"[^/\r\n\\`“”‘’\"'<>（），。；！？、()\[\]{}【】,;:：=|]"
_RELATIVE_IMAGE = rf"(?:{_NAME}[/\\])+{_NAME}{_IMAGE_SUFFIX}"
_BARE_IMAGE = re.compile(rf"{_NAME}{_IMAGE_SUFFIX}", re.I)
_FILE_IMAGE = re.compile(rf"{_PATH_CHAR}+{_IMAGE_SUFFIX}", re.I)
_QUOTE_PAIRS = {"`": "`", '"': '"', "'": "'", "<": ">", "“": "”", "‘": "’"}
_QUOTED = r"""`[^`\r\n]+`|"[^"\r\n]+"|'[^'\r\n]+'|<[^>\r\n]+>|“[^”\r\n]+”|‘[^’\r\n]+’"""
_PATH_TOKENS = re.compile(
    rf"(?P<quote>{_QUOTED})|"
    rf"(?P<url>(?!file://)[a-z][a-z0-9+.-]*://[^\s<>（）()]+)|"
    rf"(?P<rooted>(?:(?<![\w/\\]){_ROOT}|(?<![a-z0-9/\\])(?:{_URI_ROOT}|[a-z]:[/\\]))"
    rf"(?:(?:{_PATH_CHAR}+[/\\])*{_PATH_CHAR}+?{_IMAGE_SUFFIX}(?![a-z0-9._-])"
    rf"|(?:{_NAME}[/\\])*{_NAME}))|"
    rf"(?P<relative>(?<![\w/\\]){_RELATIVE_IMAGE}(?![a-z0-9._-]))",
    re.I,
)
_REFERENCE_WORD = (
    r"(?<![a-z])(?:参考(?:帧|图|画面)?|详见|见|对应帧|关键帧|"
    r"首帧|起幅|起始帧|起始画面|尾帧|落幅|结束帧|结束画面|"
    r"reference(?:\s*frame)?|ref|see|(?:opening|ending)(?:\s*frame)?|"
    r"(?:first|last|start|end)\s*frame|frame)(?![a-z])"
)
_REF_LABEL = re.compile(_REFERENCE_WORD, re.I)
_LABELED_SLOT = re.compile(rf"{_REFERENCE_WORD}\s*[:：]\s*(.+)", re.I)
_REF_PUNCT = " \t\r\n`\"'“”‘’<>:：,，.。;；!！?？-—_|()（）[]【】{}"
_REF_GROUP = rf"[（(【\[]\s*{_REFERENCE_WORD}\s*[）)】\]]"
_PATH_MARK = "\x00"
_REMOVED_GROUP = re.compile(
    rf"[（(【\[]\s*(?:{_REFERENCE_WORD}\s*[:：]?\s*)?{_PATH_MARK}"
    rf"\s*(?:{_REFERENCE_WORD})?\s*[）)】\]]",
    re.I,
)
_REMOVED_CLAUSE = re.compile(
    rf"(?:[,，;；]\s*)?(?:{_REFERENCE_WORD}\s*[:：]?\s*)?{_PATH_MARK}(?:\s*{_REF_GROUP})?",
    re.I,
)


def _unwrap_quotes(text: str) -> str:
    text = text.strip()
    if len(text) > 1 and _QUOTE_PAIRS.get(text[0]) == text[-1]:
        return text[1:-1].strip()
    return text


def _path_key(value: str) -> tuple[str, bool, bool]:
    """Normalize a reference lexically in its own path syntax."""
    if value.lower().startswith("file://"):
        try:
            uri = urlsplit(value)
        except ValueError:
            return value, False, True
        value = unquote(uri.path)
        if uri.netloc and uri.netloc.lower() != "localhost":
            value = f"//{unquote(uri.netloc)}{value}"
        elif re.match(r"^/[a-z]:/", value, re.I):
            value = value[1:]
    windows = bool(_WINDOWS_ROOT.match(value))
    rooted = windows or value.startswith(("/", "~"))
    normalized = posixpath.normpath(value.replace("\\", "/"))
    return (normalized.casefold() if windows else normalized), windows, rooted


def looks_like_file_path(text: str) -> bool:
    value = _unwrap_quotes(text)
    if re.match(_ROOT, value, re.I):
        return True
    if value != text.strip() and _FILE_IMAGE.fullmatch(value):
        return True
    return bool(_BARE_IMAGE.fullmatch(value) or re.fullmatch(_RELATIVE_IMAGE, value, re.I))


@dataclass(frozen=True)
class EvidenceCaption:
    identifier: str
    path: str
    windows: bool
    caption: str


@dataclass(frozen=True)
class BoundEvidenceId:
    """An explicit slot ID already interpreted, not text to scan again."""
    identifier: str


def build_evidence_caption_map(data: dict) -> dict[str, list[EvidenceCaption]]:
    """Index captions by shot, retaining evidence IDs and paths for legacy references."""
    by_shot: dict[str, list[EvidenceCaption]] = {}
    for item in data.get("visual_evidence", []):
        path = _unwrap_quotes(str(item.get("path") or ""))
        normalized, windows, _ = _path_key(path) if path else ("", False, False)
        shot_id = item.get("shot_id") or ""
        caption = next((clean for caption in (item.get("caption_zh"), item.get("caption_en"))
                        if (clean := resolve_frame_description(caption))), "")
        by_shot.setdefault(shot_id, []).append(
            EvidenceCaption(item.get("id") or "", normalized, windows, caption)
        )
    return by_shot


def _matching_evidence(reference: str, entries: list[EvidenceCaption]) -> EvidenceCaption | None:
    ids = [item for item in entries if item.identifier == reference]
    if ids:
        return ids[0] if len(ids) == 1 else None

    path, windows, rooted = _path_key(reference)
    exact, suffix = [], []
    for item in entries:
        if not item.path:
            continue
        key = path.casefold() if item.windows else path
        if item.path == key and (not rooted or windows == item.windows):
            exact.append(item)
        elif not rooted and item.path.endswith(f"/{key}"):
            suffix.append(item)
    matches = exact or suffix
    return matches[0] if len(matches) == 1 else None


def _frame_text_and_references(value: object, entries: list[EvidenceCaption]) -> tuple[str, list[str]]:
    """Separate standalone references from prose and remove path annotations from prose."""
    if isinstance(value, BoundEvidenceId):
        return "", [value.identifier]
    text = str(value or "").strip()
    if not text:
        return "", []
    bare = _unwrap_quotes(text)
    if re.fullmatch(r"E\d{2,}", bare) or any(item.identifier == bare for item in entries):
        return "", [bare]

    parts, references = [], []
    cursor = 0
    for token in _path_matches(text):
        start, end, reference = token
        parts.extend((text[cursor:start], _PATH_MARK))
        references.append(reference)
        cursor = end
    if not references:
        return ("", [bare]) if looks_like_file_path(text) else (text, [])

    parts.append(text[cursor:])
    remainder = "".join(parts)
    shell = _REF_LABEL.sub("", remainder).replace(_PATH_MARK, "").strip(_REF_PUNCT)
    if not shell:
        return "", references

    remainder = _REMOVED_GROUP.sub("", remainder)
    remainder = _REMOVED_CLAUSE.sub("", remainder)
    return remainder.strip(" \t,，;；:："), []


def _path_matches(text: str):
    for token in _PATH_TOKENS.finditer(text):
        if token.lastgroup == "url":
            continue
        value = token.group()
        if token.lastgroup == "quote" and not looks_like_file_path(value):
            # Quotes can contain ordinary prose with an embedded path.
            for match in _PATH_TOKENS.finditer(value[1:-1]):
                if match.lastgroup in {"rooted", "relative"}:
                    yield token.start() + 1 + match.start(), token.start() + 1 + match.end(), match.group()
            continue
        yield token.start(), token.end(), _unwrap_quotes(value)


def resolve_frame_description(
    value: object, captions: dict[str, list[EvidenceCaption]] | None = None, *, shot_id: str | None = None,
) -> str:
    """Resolve an evidence reference or retain the cleaned frame description."""
    by_shot = captions or {}
    all_entries = [item for group in by_shot.values() for item in group]
    entries = all_entries if shot_id is None else by_shot.get(shot_id, [])
    prose, references = _frame_text_and_references(value, all_entries)
    if prose:
        return prose
    resolved = [_matching_evidence(ref, entries) for ref in references]
    return "；".join(dict.fromkeys(item.caption for item in resolved if item and item.caption))


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compact(parts: list[object], separator: str = "；") -> str:
    return separator.join(str(part).strip() for part in parts if part is not None and str(part).strip())


def labeled(label: str, value: object, sep: str = "、") -> str:
    """Emit 'label：text' only when value is non-empty, preventing dangling empty labels."""
    if value is None:
        return ""
    if isinstance(value, list):
        text = compact(value, sep)
    else:
        text = str(value).strip()
    if not text:
        return ""
    return f"{label}：{text}"


def aspect_ratio(source: dict) -> str:
    if "verified_geometry" in source:
        from probe_video import display_geometry

        record = source["verified_geometry"]
        conflicting = {"rotation", "rotate", "rotation_ccw", "displaymatrix", "side_data_list", "tags",
                       "sample_aspect_ratio", "display_aspect_ratio"}
        if not isinstance(record, dict) or conflicting.intersection(source):
            raise ValueError("ambiguous source geometry; use the complete unmodified probe source")
        rotation = record.get("rotation_ccw", 0)
        if type(rotation) is not int:
            raise ValueError("invalid source geometry rotation; re-probe before framing")
        expected, _ = display_geometry(source, record.get("sample_aspect_ratio"), rotation_ccw=rotation)
        if record != expected:
            raise ValueError("stale or inconsistent source geometry; re-probe before framing")
        return record["display_aspect_ratio"]
    width, height = source.get("width"), source.get("height")
    if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
        return "保持源视频宽高比"
    divisor = gcd(width, height)
    return f"{width // divisor}:{height // divisor}"


def negative_text(negative: dict) -> str:
    labels = {
        "identity": "身份一致性",
        "anatomy": "肢体与面部",
        "wardrobe_props": "服装与道具",
        "environment": "环境连续性",
        "motion_physics": "动作与物理",
        "camera_editing": "镜头与剪辑",
        "rendering": "渲染质量",
    }
    blocks = []
    for key, label in labels.items():
        block = labeled(label, negative.get(key, []), "、")
        if block:
            blocks.append(block)
    return "；".join(blocks)


def motion_composition(shot: dict, shared: set[str], evidence_ids: set[str]) -> str:
    """Keep authored framing prose only; this field is never a frame/caption slot."""
    def reference(value: str) -> bool:
        pin = _unwrap_quotes(value.rstrip("。. "))
        return pin in evidence_ids or bool(re.fullmatch(r"E\d+", pin, re.I)) or looks_like_file_path(pin)

    def annotation(match: re.Match) -> str:
        slot = _LABELED_SLOT.fullmatch(match[1].strip())
        return "" if slot and reference(slot[1]) else match[0]

    # Remove only a labeled reference note. The general frame parser would
    # silently delete "/II" from the literal title “V  /II” or "/3" from 1 /3.
    text = re.sub(r"[（(]([^（）()]+)[）)]", annotation, shot.get("composition") or "").strip()
    if not text or text in shared or "无法从视频可靠判断" in text or "://" in text:
        return ""
    label = _LABELED_SLOT.fullmatch(text)
    value = label[1] if label else text
    pending = r"[待未](?:确认|定|核[对实]?|复核)|未知|不详|unknown|n/a|tbd"
    if reference(value) or re.fullmatch(pending, _unwrap_quotes(value.rstrip("。. ")), re.I):
        return ""
    for _, _, token in _path_matches(text):
        if not re.fullmatch(r"/[^/\\]+", token) or re.search(_IMAGE_SUFFIX + "$", token, re.I):
            return ""  # Never forward an embedded file path or splice the remaining words.
    return text


def time_precision(data: dict) -> int:
    """One clock for all cuts, including gaps, delayed starts and the source end."""
    source = data.get("source", {})
    marks = {0, source.get("duration_seconds", 0)}
    marks.update(shot[key] for shot in data.get("shots", []) for key in ("start", "end"))
    evidence = {item["timestamp"] for item in data.get("visual_evidence", [])}
    fps = source.get("fps")

    def needed(points: set, usual: int) -> int:
        ordered = sorted(Decimal(str(t)) for t in points)
        if all(t == Decimal(f"{t:.{usual}f}") for t in ordered):
            return 2
        spacing = min(b - a for a, b in zip(ordered, ordered[1:]))
        # A high nominal rate can make even a long shot's cut move by a frame.
        # It can request more digits, never supply or resnap a timestamp.
        if type(fps) in (int, float) and 10**usual < fps < float("inf"):
            spacing = min(spacing, 1 / Decimal(str(fps)))
        if spacing > Decimal(1).scaleb(-usual):
            return 2
        # Microseconds, or at least three significant digits for a finer gap.
        return max(6, 2 - spacing.adjusted())

    return max(needed(marks, 2), needed(marks | evidence, 3))


def time_text(value: int | float | Decimal, places: int) -> str:
    # For exceptional sub-nanosecond inputs use the short round-trip form
    # instead of padding every row with hundreds of zeros.
    if value == 0:
        value = 0  # Normalize signed zero at a shared cut.
    if places > 12:
        return str(int(value)) if value == int(value) else str(value).lower()
    if isinstance(value, int):
        value = Decimal(value)  # int.__format__ with 'f' passes through float.
    return f"{value:.{places}f}"


def shot_sentence(
    shot: dict, mode: str = "t2v", captions: dict[str, list[EvidenceCaption]] | None = None,
    *, layout: str = "", places: int | None = None,
) -> str:
    if places is None:
        places = time_precision({"shots": [shot]})
    time_range = f"{time_text(shot['start'], places)}-{time_text(shot['end'], places)}秒"
    camera_desc = compact([shot.get("camera_motion"), shot.get("camera_speed")], "，")
    audio_desc = compact([shot.get("speech_function"), shot.get("sound_and_music")], "，")
    opening_desc = resolve_frame_description(shot.get("opening_frame"), captions, shot_id=shot.get("id"))
    ending_desc = resolve_frame_description(shot.get("ending_frame"), captions, shot_id=shot.get("id"))

    if mode == "i2v":
        framing = compact([shot.get("shot_size"), shot.get("camera_angle")], "，")
        progression = compact([
            labeled("动作", shot.get("subject_action")),
            labeled("轨迹", shot.get("motion_trajectory")),
            labeled("表情变化", shot.get("expression_change")),
            labeled("运镜", camera_desc),
            labeled("构图", layout),
            labeled("光线变化", shot.get("lighting_change")),
            labeled("收尾状态", ending_desc),
            labeled("声音", audio_desc),
            labeled("转场", shot.get("transition_out")),
        ])
        body = compact([framing, progression], "。")
        return f"[{shot.get('id')}｜{time_range}] {body}。" if body else f"[{shot.get('id')}｜{time_range}]"

    if mode == "flf2v":
        progression = compact([
            labeled("起幅衔接", opening_desc),
            labeled("过程动作", shot.get("subject_action")),
            labeled("运动路径", shot.get("motion_trajectory")),
            labeled("表情过渡", shot.get("expression_change")),
            labeled("运镜轨迹", camera_desc),
            labeled("构图", layout),
            labeled("光线过渡", shot.get("lighting_change")),
            labeled("落幅目标", ending_desc),
            labeled("声音", audio_desc),
            labeled("转场", shot.get("transition_out")),
        ])
        return f"[{shot.get('id')}｜{time_range}] {progression}。" if progression else f"[{shot.get('id')}｜{time_range}]"

    # Default: t2v
    visual = compact([
        shot.get("shot_size"), shot.get("camera_angle"), shot.get("focal_length"),
        shot.get("composition"), shot.get("depth_of_field"),
    ], "，")
    progression = compact([
        labeled("起始画面", opening_desc),
        labeled("主体动作", shot.get("subject_action")),
        labeled("运动轨迹", shot.get("motion_trajectory")),
        labeled("表情变化", shot.get("expression_change")),
        labeled("运镜", camera_desc),
        labeled("光线变化", shot.get("lighting_change")),
        labeled("结束画面", ending_desc),
        labeled("声音", audio_desc),
        labeled("衔接", shot.get("transition_out")),
    ])
    body = compact([visual, progression], "。")
    return f"[{shot.get('id')}｜{time_range}] {body}。" if body else f"[{shot.get('id')}｜{time_range}]"


def lighting_text(lighting: dict) -> str:
    return compact([
        lighting.get("type"), lighting.get("direction"), lighting.get("intensity"),
        lighting.get("color_temperature"), lighting.get("contrast"),
    ], "，")


def compile_chinese_positive(
    data: dict, mode: str = "t2v", *, captions: dict[str, list[EvidenceCaption]] | None = None,
) -> str:
    # Honor fluent agent-authored Chinese prose when explicitly provided.
    authored = data.get("chinese_prompt")
    if isinstance(authored, dict):
        mode_override = authored.get(f"positive_{mode}")
        if isinstance(mode_override, str) and mode_override.strip():
            return mode_override.strip() + "\n"
        if mode == "t2v" and isinstance(authored.get("positive"), str) and authored["positive"].strip():
            return authored["positive"].strip() + "\n"

    source = data["source"]
    global_data = data["global"]
    places = time_precision(data)
    duration = time_text(source["duration_seconds"], places)
    if captions is None:
        captions = build_evidence_caption_map(data)
    # A first/last frame cannot constrain spacing during a move. Only recreation
    # carries source composition forward; a transfer needs its own target layout.
    recreate = (mode in {"i2v", "flf2v"}
                and data.get("intent", {}).get("task_mode", "recreate") == "recreate")
    locks = global_data.get("continuity_invariants")
    if isinstance(locks, str):
        locks = [locks]
    shared = {v.strip() for v in locks if isinstance(v, str)} if isinstance(locks, list) else set()
    evidence_ids = {item.identifier for group in captions.values() for item in group}
    shots = "\n".join(
        shot_sentence(shot, mode=mode, captions=captions, places=places,
                      layout=motion_composition(shot, shared, evidence_ids) if recreate else "")
        for shot in data["shots"]
    )

    if mode == "i2v":
        header = f"基于参考首帧生成约 {duration} 秒的动态视频，保持首帧的主体外观、服装与场景结构不变，重点驱动以下动作与运镜："
        motion_notes = compact([
            labeled("节奏控制", global_data.get("pacing_logic")),
            labeled("连续性约束", global_data.get("continuity_invariants", []), "、"),
        ])
        parts = [header, shots]
        if motion_notes:
            parts.append(motion_notes + "。")
        return "\n".join(parts).strip() + "\n"

    if mode == "flf2v":
        header = f"在参考首帧与尾帧之间生成约 {duration} 秒的平滑过渡视频，自然衔接两帧间的主体动作、镜头运动与光线变化："
        motion_notes = compact([
            labeled("节奏控制", global_data.get("pacing_logic")),
            labeled("连续性约束", global_data.get("continuity_invariants", []), "、"),
        ])
        parts = [header, shots]
        if motion_notes:
            parts.append(motion_notes + "。")
        return "\n".join(parts).strip() + "\n"

    # Default: t2v
    header = f"约 {duration} 秒、{aspect_ratio(source)} 画幅视频。"
    scene_parts = compact([
        global_data.get("visual_style"),
        global_data.get("subject_archetype"),
        labeled("外观特征", global_data.get("identity_anchors", []), "、"),
        labeled("服装与材质", global_data.get("wardrobe_material_anchors", []), "、"),
        global_data.get("environment"),
        labeled("空间层次", global_data.get("foreground_midground_background")),
        global_data.get("time_and_weather"),
        labeled("光线", lighting_text(global_data.get("lighting", {}))),
        labeled("色彩与质感", global_data.get("palette_and_materials")),
    ], "；")
    rhythm = compact([
        labeled("叙事推进", global_data.get("narrative_logic")),
        labeled("节奏控制", global_data.get("pacing_logic")),
        labeled("连续性保持", global_data.get("continuity_invariants", []), "、"),
    ], "；")
    paragraphs = [compact([header, scene_parts + "。" if scene_parts else ""], " "), shots]
    if rhythm:
        paragraphs.append(rhythm + "。")
    return "\n".join(p for p in paragraphs if p.strip()).strip() + "\n"


def language_prompt(sections: list[tuple[str, str]]) -> str:
    non_empty = [(heading, text.strip()) for heading, text in sections if text and text.strip()]
    return "\n\n".join(f"{heading}\n\n{text}" for heading, text in non_empty) + "\n"


def h3_text_ratio(source: dict) -> str:
    """Use H3's exact T2V spelling; never round a nearby source ratio."""
    ratio = aspect_ratio(source)
    return "21:9" if ratio == "7:3" else ratio


def h3_forbids_dialogue(soundscape: str) -> bool:
    """Only complete target-mix declarations, never a keyword inside prose or a title."""
    label = r"^(?:目标|成片|最终)?(?:声景|声音设计|声音|混音|音轨|音频)\s*[:：]\s*"
    value = soundscape.strip().rstrip("。.!！；; ")
    scope = r"(?:(?:全程|全片|全段|整段|整片|从头到尾)\s*)?"
    ban = r"(?:无|没有|不加|不含|(?:禁止|严禁|不要|不允许|不得)(?:有|加入|出现)?)\s*(?:(?:任何|所有|一切)\s*)?"
    lock = scope + rf"(?:静音|无声|{ban}(?:声音|对白|人声|台词|对话))"
    # These standalone mix clauses can accompany a voice ban; they don't establish one.
    other = scope + rf"(?:{ban}(?:配乐|音乐|背景音乐|环境声|音效)|只(?:保)?留环境声)"
    forbidden = False
    # Repeated adjacent exclamation marks strengthen a statement, not add an empty clause.
    # Do not split questions, ellipses or colon-prefixed qualifiers as declarations.
    for clause in re.split(r"[，,。.；;、]|[！!]+", value):
        # A later clause may restate the target label, or qualify the entire instruction.
        clause = re.sub(label, "", clause.strip())
        if re.fullmatch(lock, clause):
            forbidden = True
        elif not re.fullmatch(other, clause):
            return False  # A qualifier, exception, or free-form mix needs human review.
    return forbidden


def h3_static_layers(data: dict, descriptions: list[str], context: list[str]) -> str:
    """Copy a verified depth order, never infer who crosses whom or when."""
    scene, shot = data["global"], data["shots"][0]
    value = scene.get("foreground_midground_background")
    if not isinstance(value, str) or value.splitlines() != [value]:
        return ""
    # Keep authored locks and exclusions authoritative. Don't try to decide
    # which of them a new order could safely coexist with.
    if (shot.get("continuity_anchors") or scene.get("continuity_invariants")
            or scene.get("identity_anchors") or scene.get("wardrobe_material_anchors")
            or any(data.get("negative_constraints", {}).values()) or data["english_prompt"]["negative"].strip()
            or data.get("chinese_prompt") or shot.get("effects")):
        return ""
    if any(shot[key].strip().lower() not in {"", "cut", "无", "无转场"} for key in ("transition_in", "transition_out")):
        return ""
    pacing = scene.get("pacing_logic", "")
    if not isinstance(pacing, str) or re.search(r"转场|换|切", pacing):
        return ""
    fixed = r"(?:全程)?(?:固定(?:机位|镜头)?|(?:机位|镜头|相机|摄影机)(?:固定|静止|不动)|无运镜)。?"
    if not re.fullmatch(fixed, shot["camera_motion"].strip()):
        return ""
    if not re.fullmatch(r"(?:无|零|0|静止|不动|固定)?", shot["camera_speed"].strip()):
        return ""
    # Only a lens-only unknown is demonstrably unrelated to the spatial assignment.
    lens = r"(?:无法(?:从视频)?可靠判断)?(?:原始|原片)?(?:镜头|实际)?(?:焦距|焦段)(?:不详|未知|未定)?。?"
    if any(not isinstance(item, str) or not re.fullmatch(lens, item.strip()) for item in data["uncertainties"]):
        return ""
    clauses = re.split(r"[,，;；、]", value.strip().removesuffix("。"))
    if not 2 <= len(clauses) <= 3:
        return ""
    # Use whole, distinct subject descriptions, not a partial name, gallery
    # order or a guess about the meaning of left and right.
    names = [item.strip() for item in descriptions]
    planes, assigned = set(), set()
    for clause in clauses:
        match = re.fullmatch(r"(前景|中景|后景|背景)\s*(.+)", clause.strip())
        if not match:
            return ""
        plane, tail = match.groups()
        alternatives = {tail, re.sub(r"^[：:是为]\s*", "", tail)}
        matches = [name for name in names if name in alternatives and re.fullmatch(r"[\u3400-\u9fff]+", name)]
        if len(matches) != 1:
            return ""
        name = matches[0]
        plane = "后景" if plane == "背景" else plane
        if plane in planes or name in assigned or re.search(r"左|右|待|未知|未定|未核|未确认|不详", name):
            return ""
        planes.add(plane)
        assigned.add(name)
    if names[0] not in assigned or not any(names[0] in part for part in context):
        return ""
    # Gallery observations are never positive input. Defer if they identify a
    # competing depth order or an unresolved relationship, even mid-shot.
    for frame in data["visual_evidence"]:
        if any(re.search(r"前|后|中景|背景|盖|遮|挡|层序|待核|未确认|不确定|无法|全程|始终|"
                         r"foreground|background|behind|in front|uncertain|unknown", frame[key], re.I)
               for key in ("caption_zh", "caption_en")):
            return ""
    # Existing staging, even if it might agree, takes priority over adding
    # a second layout. Don't mistake shot size (e.g. 中景) for blocking.
    # Even a visibility or lettering requirement can conflict with passing
    # behind something. Preserve the existing shot instead of resolving it.
    review = (r"前|后|近|远|中景|背景|背面|空间|层|纵深|遮|挡|盖|压|掩|隐|藏|露|见|字|读|辨|清晰|清楚|"
              r"交叠|重叠|重合|相交|交错|错开|穿过|绕|镜头|相机|摄影机|移机|换|变成|转场|切|"
              r"位置|站位|相对|构图|待核|未确认|不确定|foreground|mid[ _-]*ground|background|layer|"
              r"spatial|layout|occlu|depth|behind|in front|position|visible|hidden|legible|readable")
    size = shot["shot_size"].strip()
    visual = ["" if size == "中景" else size, shot["camera_angle"], shot["composition"],
              shot.get("depth_of_field", ""), scene.get("narrative_logic", ""), scene.get("subject_archetype", ""),
              scene.get("time_and_weather", ""), *names, *context]
    if any(not isinstance(part, str) or re.search(review, part, re.I) for part in visual):
        return ""
    return value.strip()


def h3_static_focus(value: object, visual: list[str], uncertainties: list) -> str:
    """Carry a two-zone observation, never infer focus from the actor order or the lens."""
    if not isinstance(value, str) or value.splitlines() != [value]:
        return ""
    # Don't resolve a focus hold or a competing lettering/detail lock here.
    # Uncertainty about the lens's focal length alone is not about visible blur.
    review = (r"景深|焦(?!距|段)|虚|糊|清晰|清楚|锐利|看得?清|辨|字|原文|读|编号|牌匾|招牌|标签|标识|商标|"
              r"logo|text|legible|readable|focus|sharp|blur|depth[ _-]*of[ _-]*field|\bdof\b")
    if any(not isinstance(part, str) or re.search(review, part, re.I)
           for part in [*visual, *uncertainties]):
        return ""
    clauses = re.split(r"[,，;；、]", value.strip().removesuffix("。"))
    if len(clauses) != 2:
        return ""
    # Both clauses must refer to unnamed zones on one axis. Don't try to
    # bind abbreviated names to subjects or extract half a focus change.
    zones = {"前景": "near", "中景": "mid", "后景": "far", "背景": "far",
             "画左": "left", "左侧": "left", "画面左侧": "left",
             "画右": "right", "右侧": "right", "画面右侧": "right"}
    pattern = (rf"({'|'.join(zones)})\s*(?:始终)?(?:保持)?"
               r"(?:(清晰|清楚|在焦内|合焦|锐利)|"
               r"(?:(?:轻微|稍微|略微|轻|略|微|稍)?(?:虚化|虚焦|虚)|在焦外)(?:但(?:轮廓)?仍?可辨认?)?)")
    planes, sharp = set(), 0
    for clause in clauses:
        match = re.fullmatch(pattern, clause.strip())
        if not match:
            return ""
        zone, clear = match.groups()
        planes.add(zones[zone])
        sharp += bool(clear)
    if sharp != 1 or len(planes) != 2 or not (planes <= {"near", "mid", "far"} or planes == {"left", "right"}):
        return ""
    return value.strip()


def h3_prose_has_path(value: str, field: str) -> bool:
    """Only disambiguate numeric separators inside reviewed continuity locks."""
    if looks_like_file_path(value):
        return True
    if (field not in {"continuity_anchors", "continuity_invariants"}
            or _LABELED_SLOT.search(value)
            or re.search(rf"参考|附件|文件|路径|素材|证据|[首尾]帧|{_IMAGE_SUFFIX}", value, re.I)):
        return any(_path_matches(value))
    for start, end, _ in _path_matches(value):
        # Check each exact span, never skip a whole quote or rewrite the lock.
        before, token, after = value[:start], value[start:end], value[end:]
        sign = re.search(r"(?:牌面|招牌|门牌|站牌|铭牌|标牌|号牌|牌匾|原字|字样|标签)(?:编号)?\s*[:：]?\s*"
                         r"""(["'“‘])\s*[A-Za-z]*[0-9]+\s+$""", before)
        if (sign and re.fullmatch(r"/[0-9]+", token)
                and after.lstrip().startswith(_QUOTE_PAIRS[sign[1]])):
            continue
        margin = re.search(r"(?:留出?|空出)\s*([1-9][0-9]?)\s+$", before)
        fraction = re.fullmatch(r"/([1-9][0-9]?)(空白|留白|负空间)?", token)
        if (margin and fraction and int(margin[1]) < int(fraction[1])
                and (fraction[2] or re.match(r"\s+(?:空白|留白|负空间)", after))):
            continue
        return True
    return False


def h3_prompt(data: dict, mode: str) -> str:
    """Render one reviewed continuous take. No generic prose, model calls or guessed speakers."""
    if len(data["shots"]) != 1:
        raise ValueError("h3: select a single continuous shot; hand cuts to tudou-single-h3")
    shot = data["shots"][0]
    source = data["source"]
    seconds = source["duration_seconds"]
    if shot["start"] != 0 or shot["end"] != seconds:
        raise ValueError("h3: a single shot must cover the entire clip")
    if not 4 <= seconds <= 15 or not float(seconds).is_integer():
        raise ValueError("h3: base MiniMax-H3 duration must be 4–15 whole seconds; do not retime silently")
    if "h3" in data.get("execution_parameters", {}):
        raise ValueError("h3: offline only; remove execution_parameters.h3")
    if data["intent"].get("task_mode") == "transfer":
        raise ValueError("h3: transfer needs reviewed target identities and frames in tudou-single-h3")

    brief = data.get("target_prompts", {}).get("h3")
    required = {"subjects", "dialogue", "soundscape", "music"}
    if not isinstance(brief, dict) or set(brief) != required:
        raise ValueError("target_prompts.h3 requires only subjects, dialogue, soundscape and music; "
                         "extra references need a separate reference workflow")

    def prose(value: object, field: str) -> str:
        if (not isinstance(value, str) or not value.strip() or value.splitlines() != [value]
                or re.search(r"<\s*/?\s*(?:d|subject)\b|\[shot\s+\d+\]", value, re.I)):
            raise ValueError(f"h3: {field} needs one line without section, speaker or dialogue wrappers")
        if field != "dialogue.text":
            status = r"(?:[待未](?:确认|定|核[对实]?|复核)|未知|不详|unknown|n/a|tbd)"
            pending = re.fullmatch(r"(?:E\d+[\W_]*)?" + status, value.strip().strip(_REF_PUNCT), re.I)
            if field in {"soundscape", "music"}:
                # Recognize an entire labeled status, not words within an approved mix or track title.
                label = r"(?:(?:原片|目标)?(?:原声|录音|音轨|音频|声景|现场声|环境声|配乐|背景音乐|音乐|BGM)\s*[:：]?\s*)?"
                pending = pending or re.fullmatch(
                    label + r"(?:暂\s*)?" + status, value.strip().strip(_REF_PUNCT + "…").strip(), re.I)
            if "无法从视频可靠判断" in value or pending or h3_prose_has_path(value, field):
                raise ValueError(f"h3: {field} needs a reviewed description, not a path or placeholder")
        return value

    def shot_fact(value: str, field: str) -> str:
        text = prose(value, field)
        if not re.search(r"[\u3400-\u9fff]", text):
            raise ValueError(f"h3: {field} needs Chinese shot prose; hand other languages to tudou-single-h3")
        return text

    evidence = {item["id"]: item for item in data["visual_evidence"]}

    def endpoint(field: str, role: str, pinned: bool) -> str:
        value = shot[field]
        frame = evidence.get(value)
        if pinned and (not frame or frame["role"] != role):
            raise ValueError(f"h3: {field} must be an explicit {role} evidence ID")
        if frame:
            # Legacy keyframe selection strips outer quotes/space. Never approve one
            # exact ID here while exporting a different (possibly analysis-only) ID.
            if _unwrap_quotes(value) != value:
                raise ValueError(f"h3: {field} needs an evidence ID without outer quotes or whitespace")
            if frame["role"] != role:
                raise ValueError(f"h3: {field} is not {role} evidence")
            value = frame["caption_zh"]
        if re.fullmatch(r"E\d+", value.strip(_REF_PUNCT), re.I):
            raise ValueError(f"h3: unresolved {field}; use exact evidence IDs or visual descriptions")
        return shot_fact(value, field)

    opening = endpoint("opening_frame", "opening", mode != "t2v")
    ending = endpoint("ending_frame", "ending", mode == "flf2v")
    first, last = (evidence.get(shot[key]) for key in ("opening_frame", "ending_frame"))
    if first and last and last["timestamp"] <= first["timestamp"]:
        raise ValueError("h3: ending_frame evidence must follow opening_frame")
    if mode == "t2v":
        if any(type(source.get(key)) is not int for key in ("width", "height")):
            raise ValueError("h3: text-to-video aspect ratio needs reviewed source dimensions")
        ratio = h3_text_ratio(source)
        if ratio not in {"21:9", "16:9", "4:3", "1:1", "3:4", "9:16"}:
            raise ValueError("h3: confirm a supported text-to-video aspect ratio; do not crop silently")
        format_note = f"纯文本，{ratio}，不附参考图"
    else:
        format_note = "仅首帧定起幅，画幅随输入" if mode == "i2v" else "首帧定起幅、尾帧定落幅，画幅随输入"

    subjects = brief["subjects"]
    if not isinstance(subjects, list) or not subjects:
        raise ValueError("h3: subjects needs at least one described entity")
    labels = {"character": "人物", "scene": "场景", "object": "物件"}
    descriptions, identities = [], set()
    for n, entry in enumerate(subjects, 1):
        if (not isinstance(entry, dict) or set(entry) != {"role", "description"}
                or not isinstance(entry["role"], str) or entry["role"] not in labels):
            raise ValueError(f"h3: subjects[{n-1}] needs role (character/scene/object) and description")
        description = prose(entry["description"], f"subjects[{n-1}].description")
        if entry["role"] == "character":
            if description.strip() in identities:
                raise ValueError("h3: distinguish character positions or roles in subjects")
            identities.add(description.strip())
        descriptions.append(description)

    def millis(value: object) -> int:
        if type(value) not in (int, float) or not 0 <= value <= seconds or round(value * 1000) / 1000 != value:
            raise ValueError("h3: dialogue times must be within this clip, to millisecond precision")
        return round(value * 1000)

    def timestamp(ms: int) -> str:
        return f"00:{ms // 1000:02d}.{ms % 1000:03d}"

    if not isinstance(brief["dialogue"], list):
        raise ValueError("h3: dialogue must be a list; use [] for no dialogue")
    speakers, lines, previous = set(), [], 0
    for line in brief["dialogue"]:
        if not isinstance(line, dict) or set(line) != {"speaker", "start", "end", "text"}:
            raise ValueError("h3: each dialogue line needs speaker, start, end and text")
        n = line["speaker"]
        if type(n) is not int or not 1 <= n <= len(subjects) or subjects[n - 1]["role"] != "character":
            raise ValueError("h3: dialogue speaker must identify a numbered character")
        start, end = millis(line["start"]), millis(line["end"])
        if not previous <= start < end:
            raise ValueError("h3: dialogue must be ordered, non-overlapping and nonempty")
        previous = end
        speakers.add(n)
        words = prose(line["text"], "dialogue.text")
        lines.append(f"{timestamp(start)}–{timestamp(end)} S{n}：<d>{words}</d>")

    definitions, retention = [], []
    if mode == "t2v":
        retention.append("主体按文字定义，不附参考图。")
    for n, entry in enumerate(subjects, 1):
        speaker = f" (S{n})" if n in speakers else ""
        definitions.append(f"<Subject {n}>{speaker}：{labels[entry['role']]}，{descriptions[n-1]}")
        anchor = {
            "character": "身份与衣着独立；" + (f"口型只跟随 S{n} 的对白时间窗" if n in speakers else "不接别人的台词"),
            "scene": "空间方向和光源关系连续",
            "object": "材质、形状和接触关系连续",
        }[entry["role"]]
        retention.append(f"<Subject {n}>：{anchor}。")

    def observed(*fields: str) -> str:
        return compact([shot_fact(shot[key], key) for key in fields])

    scene = data["global"]
    locks = [prose(value, "global").strip() for value in (
        scene.get("visual_style"), scene.get("environment"), lighting_text(scene.get("lighting", {})),
        scene.get("palette_and_materials")) if value]
    for record, field in ((scene, "continuity_invariants"), (shot, "continuity_anchors")):
        values = record.get(field, [])
        if not isinstance(values, list):
            raise ValueError(f"h3: {field} must be a list of reviewed descriptions")
        locks.extend(prose(value, field).strip() for value in values)
    lock = compact(list(dict.fromkeys(locks)))
    framing = observed("shot_size", "camera_angle", "composition")
    action = observed("subject_action", "motion_trajectory")
    camera = observed("camera_motion")
    changes = compact([prose(shot[key], key) for key in
                       ("camera_speed", "expression_change", "lighting_change") if shot.get(key)])
    if data["intent"].get("task_mode", "recreate") == "recreate":
        focus = h3_static_focus(shot.get("depth_of_field"),
                                [*descriptions, lock, opening, framing, action, camera, changes, ending],
                                data["uncertainties"])
        framing = compact([framing, labeled("景深", focus)])
        if mode == "t2v":
            layers = h3_static_layers(data, descriptions, [lock, opening, action, changes, ending])
            lock = compact([lock, labeled("空间层次", layers)])
    detail = compact([framing, labeled("<Subject 1>", action), labeled("运镜", camera), changes])
    sound = prose(brief["soundscape"], "soundscape")
    music = prose(brief["music"], "music")
    if lines and h3_forbids_dialogue(sound):
        raise ValueError("h3: soundscape forbids dialogue; confirm silence or the timed lines before export")
    return "\n".join([
        "subject_definitions:", *definitions,
        "summary:", f"{int(seconds)} 秒，{format_note}，连续单镜。<Subject 1>：{shot['subject_action']}。",
        "retention_analysis:", *retention,
        "detailed_description:", lock or "遵循上述主体设定，保持空间关系。",
        f"[Shot 1] 00:00.000–{timestamp(millis(seconds))}",
        f"起幅：{opening}", detail, f"落幅：{ending}", *lines,
        "overall_soundscape:", sound + ("；对白限上述时间窗" if lines else "；无对白"),
        "non_diegetic_music:", music, "",
    ])


def native_prompt(
    data: dict,
    target: str,
    profile: dict,
    chinese_positive: str,
    english_positive: str,
    mode: str,
) -> tuple[str, str | None]:
    """Produce a paste-ready model-native prompt without injecting meta-commentary prefixes."""
    if target == "h3":
        return h3_prompt(data, mode), profile.get("warning")
    supplied = data.get("target_prompts", {}).get(target)
    if isinstance(supplied, str) and supplied.strip():
        text = supplied.strip() + "\n"
    elif isinstance(supplied, dict):
        mode_key = f"native_prompt_{mode}"
        candidate = supplied.get(mode_key) or supplied.get("native_prompt")
        if isinstance(candidate, str) and candidate.strip():
            text = candidate.strip() + "\n"
        else:
            text = chinese_positive if profile.get("native_language") == "zh" else english_positive
    else:
        text = chinese_positive if profile.get("native_language") == "zh" else english_positive

    warnings: list[str] = []
    if profile.get("warning"):
        warnings.append(str(profile["warning"]))
    max_words = profile.get("max_native_words")
    if isinstance(max_words, int) and max_words > 0 and profile.get("native_language") == "en":
        word_count = len(text.split())
        if word_count > max_words:
            warnings.append(
                f"Compiled English native prompt has {word_count} words, exceeding the {max_words}-word guidance for '{target}'."
            )
    return text, (" ".join(warnings) if warnings else None)


def timeline_markdown(data: dict, *, captions: dict[str, list[EvidenceCaption]] | None = None) -> str:
    headers = [
        "镜号", "时间/时长", "景别", "机位/角度", "焦段/景深", "构图", "起始画面",
        "主体动作/表情", "运镜/速度", "光线/色彩/材质", "字幕/语言功能", "音效/BGM", "结束画面", "转场/剪辑", "置信度",
    ]
    rows = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    if captions is None:
        captions = build_evidence_caption_map(data)
    scene = data["global"]
    lighting = lighting_text(scene.get("lighting", {}))
    places = time_precision(data)
    for shot in data["shots"]:
        start, end = time_text(shot["start"], places), time_text(shot["end"], places)
        # Keep ordinary exports byte-stable. On the finer clock compute the
        # displayed length from the same endpoints, not a third rounded value.
        if places == 2 and shot["end"] < 2**53:
            duration = shot["end"] - shot["start"]
        else:
            duration = Decimal(end) - Decimal(start)
        cells = [
            shot["id"], f"{start}-{end}s / {time_text(duration, places)}s",
            shot["shot_size"], shot["camera_angle"], compact([shot.get("focal_length"), shot.get("depth_of_field")], "/"),
            shot["composition"], resolve_frame_description(shot["opening_frame"], captions, shot_id=shot["id"]),
            compact([shot["subject_action"], shot["expression_change"]]),
            compact([shot["camera_motion"], shot["camera_speed"]]),
            compact([lighting, scene.get("palette_and_materials"), shot.get("lighting_change")]),
            compact([labeled("字幕", shot.get("subtitle_function")), labeled("语言", shot.get("speech_function"))]),
            shot["sound_and_music"], resolve_frame_description(shot["ending_frame"], captions, shot_id=shot["id"]),
            compact([labeled("入", shot["transition_in"]), labeled("出", shot["transition_out"])]),
            f"{float(shot['confidence']):.2f}",
        ]
        safe = [(str(cell).strip() or "无法从视频可靠判断").replace("|", "\\|").replace("\r", " ").replace("\n", " ")
                for cell in cells]
        rows.append("| " + " | ".join(safe) + " |")
    return "\n".join(rows) + "\n"


def _output_root(output_dir: Path, *, create: bool = False) -> Path:
    path = Path(output_dir)
    if path.is_symlink():
        raise ValueError(f"refusing symbolic link output directory: {path}")
    if path.exists():
        if not path.is_dir():
            raise ValueError(f"output path is not a directory: {path}")
    elif create:
        path.mkdir(parents=True, exist_ok=True)
        if path.is_symlink():
            raise ValueError(f"refusing symbolic link output directory: {path}")
    return path.resolve()


def _ensure_child_dir(parent: Path, name: str, *, create: bool = False) -> Path:
    raw = parent / name
    if raw.is_symlink():
        raise ValueError(f"refusing symbolic link output folder: {raw}")
    if raw.exists() and not raw.is_dir():
        raise ValueError(f"output folder is not a directory: {raw}")
    if create and not raw.exists():
        raw.mkdir(parents=True, exist_ok=True)
    if raw.is_symlink():
        raise ValueError(f"refusing symbolic link output folder: {raw}")
    resolved = raw.resolve()
    if resolved != parent.resolve() / name or resolved.parent != parent.resolve():
        raise ValueError(f"output folder escapes output directory: {raw}")
    return resolved


def _checked_output_target(target: Path, expected_dir: Path, *, overwrite: bool) -> Path:
    expected = expected_dir.resolve()
    if target.is_symlink():
        raise ValueError(f"refusing symbolic link output target: {target}")
    if target.parent != expected:
        raise ValueError(f"output target escapes authorized directory: {target}")
    resolved = target.resolve()
    if not resolved.is_relative_to(expected) or resolved.parent != expected:
        raise ValueError(f"output target escapes authorized directory: {target}")
    if target.exists() and not target.is_file():
        raise ValueError(f"output target is not a regular file: {target}")
    if not overwrite and os.path.lexists(target):
        raise ValueError(f"refusing to overwrite existing output: {target}")
    return resolved


def _write_output_bytes(
    target: Path, payload: bytes, *, expected_dir: Path, overwrite: bool,
) -> Path:
    resolved = _checked_output_target(target, expected_dir, overwrite=overwrite)
    if overwrite:
        # Never truncate an existing inode in place: replacing the directory entry
        # leaves any external hard link to the previous inode untouched.
        expected = expected_dir.resolve()
        fd, staged_name = tempfile.mkstemp(prefix=".tmp-", dir=expected)
        staged = Path(staged_name)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
            if target.is_symlink() or resolved.is_symlink():
                raise ValueError(f"refusing symbolic link output target: {target}")
            os.replace(staged, resolved)
        except BaseException:
            try:
                staged.unlink()
            except OSError:
                pass
            raise
        return resolved
    flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    try:
        fd = os.open(resolved, flags, 0o644)
    except FileExistsError as exc:
        raise ValueError(f"refusing to overwrite existing output: {resolved}") from exc
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
    except BaseException:
        try:
            os.unlink(resolved)
        except OSError:
            pass
        raise
    return resolved


def _write_output_text(
    target: Path, text: str, *, expected_dir: Path, overwrite: bool,
) -> Path:
    return _write_output_bytes(target, text.encode("utf-8"), expected_dir=expected_dir, overwrite=overwrite)


def _copy_output_file(
    source: Path, target: Path, *, expected_dir: Path, overwrite: bool,
) -> Path:
    resolved = _checked_output_target(target, expected_dir, overwrite=overwrite)
    if source.resolve() == resolved and resolved.is_file() and not resolved.is_symlink():
        return resolved
    payload = source.read_bytes()
    return _write_output_bytes(target, payload, expected_dir=expected_dir, overwrite=overwrite)


def check_output_tree(
    output_dir: Path, planned: dict[str, tuple[Path, str]],
    keyframes: list[dict], root_names: tuple[str, ...], *, overwrite: bool,
) -> None:
    """Reject escaping, symlinked or occupied outputs before any file is written."""
    root = Path(output_dir)
    if root.is_symlink():
        raise ValueError(f"refusing symbolic link output directory: {root}")
    if root.exists() and not root.is_dir():
        raise ValueError(f"output path is not a directory: {root}")
    root_resolved = root.resolve()
    folders = {}
    for folder in ("evidence_frames", "keyframes"):
        raw = root / folder
        if raw.is_symlink():
            raise ValueError(f"refusing symbolic link output folder: {raw}")
        if raw.exists() and not raw.is_dir():
            raise ValueError(f"output folder is not a directory: {raw}")
        resolved = raw.resolve()
        if resolved != root_resolved / folder or resolved.parent != root_resolved:
            raise ValueError(f"output folder escapes output directory: {raw}")
        folders[folder] = resolved
    targets = [(folders["evidence_frames"] / filename, folders["evidence_frames"])
               for _, filename in planned.values()]
    targets += [(folders["keyframes"] / entry["filename"], folders["keyframes"]) for entry in keyframes]
    targets += [(root_resolved / name, root_resolved) for name in root_names]
    for target, expected in targets:
        _checked_output_target(target, expected, overwrite=overwrite)


def plan_evidence(data: dict) -> dict[str, tuple[Path, str]]:
    """Check every source before replacing any part of an existing package."""
    planned = {}
    allowed_suffixes = {".jpg", ".jpeg", ".png", ".webp"}
    seen_ids, seen_names = set(), set()
    for item in data["visual_evidence"]:
        evidence_id, shot_id = item.get("id"), item.get("shot_id")
        if not is_safe_id(evidence_id):
            raise ValueError(f"unsafe visual evidence id: {evidence_id!r}")
        if not is_safe_id(shot_id):
            raise ValueError(f"unsafe shot id: {shot_id!r}")
        if evidence_id.casefold() in seen_ids:
            raise ValueError(f"duplicate visual evidence id: {evidence_id!r}")
        seen_ids.add(evidence_id.casefold())
        source = Path(item["path"]).expanduser().resolve()
        if not source.is_file():
            raise OSError(f"visual evidence image not found: {source}")
        suffix = source.suffix.lower()
        if suffix not in allowed_suffixes:
            raise ValueError(f"unsupported visual evidence image type: {source}")
        filename = f"{evidence_id}_{float(item['timestamp']):010.3f}s{suffix}"
        if Path(filename).name != filename or "\\" in filename or ":" in filename:
            raise ValueError(f"unsafe visual evidence filename: {filename!r}")
        if filename.casefold() in seen_names:
            raise ValueError(f"duplicate visual evidence filename: {filename}")
        seen_names.add(filename.casefold())
        planned[evidence_id] = (source, filename)
    return planned


def plan_keyframes(
    planned: dict[str, tuple[Path, str]],
    choices: dict[str, tuple[str, str | None]],
) -> list[dict]:
    entries, seen = [], set()
    for shot_id, (first_id, last_id) in choices.items():
        if not is_safe_id(shot_id):
            raise ValueError(f"unsafe shot id: {shot_id!r}")
        for role, identifier in (("first", first_id), ("last", last_id)):
            if identifier is None:
                continue
            if not is_safe_id(identifier):
                raise ValueError(f"unsafe visual evidence id: {identifier!r}")
            if identifier not in planned:
                raise ValueError(f"unknown visual evidence id for keyframe: {identifier}")
            filename = f"{shot_id}_{role}{Path(planned[identifier][1]).suffix}"
            if Path(filename).name != filename or "\\" in filename or ":" in filename:
                raise ValueError(f"unsafe keyframe filename: {filename!r}")
            if filename.casefold() in seen:
                raise ValueError(f"duplicate keyframe filename: {filename}")
            seen.add(filename.casefold())
            entries.append(dict(shot_id=shot_id, role=role, identifier=identifier, filename=filename))
    return entries


def check_overwrite_layout(
    output_dir: Path, planned: dict[str, tuple[Path, str]],
    choices: dict[str, tuple[str, str | None]], has_negative: bool,
) -> None:
    """Do not delete old files or leave stale conditioning inputs next to a new plan."""
    expected = {filename for _, filename in planned.values()}
    slots = {
        f"{shot_id}_{role}{Path(planned[identifier][1]).suffix}"
        for shot_id, pair in choices.items()
        for role, identifier in zip(("first", "last"), pair) if identifier is not None
    }
    if not has_negative and (output_dir / "negative_prompt.txt").exists():
        raise ValueError("--overwrite would leave a stale negative prompt; use a new output directory")
    for folder, names, pattern in (
        ("evidence_frames", expected, r"_\d+\.\d{3}s\.(?:jpe?g|png|webp)$"),
        ("keyframes", slots, r"_(?:first|last)\.(?:jpe?g|png|webp)$"),
    ):
        directory = output_dir / folder
        if directory.is_symlink():
            raise ValueError(f"refusing symbolic link output folder: {directory}")
        if not directory.exists():
            continue
        folded = {name.casefold() for name in names}
        for item in directory.glob("*"):
            if item.name.casefold() not in folded and re.search(pattern, item.name, re.I):
                raise ValueError(f"--overwrite would leave stale {folder}; use a new output directory")


def compile_visual_evidence(
    data: dict, output_dir: Path, planned: dict[str, tuple[Path, str]] | None = None,
    *, overwrite: bool = False,
) -> list[dict]:
    if planned is None:
        planned = plan_evidence(data)
    root = _output_root(output_dir, create=True)
    evidence_dir = _ensure_child_dir(root, "evidence_frames", create=True)
    for name in ("evidence_gallery.md", "visual_evidence.json"):
        _checked_output_target(root / name, root, overwrite=overwrite)
    targets = {}
    for item in data["visual_evidence"]:
        source, filename = planned[item["id"]]
        raw = root / "evidence_frames" / filename
        targets[item["id"]] = (source, raw)
        _checked_output_target(raw, evidence_dir, overwrite=overwrite)
    records = []
    gallery = ["# Visual evidence frames", ""]
    places = max(3, time_precision(data))
    for item in data["visual_evidence"]:
        source, raw = targets[item["id"]]
        filename = raw.name
        target = _copy_output_file(source, raw, expected_dir=evidence_dir, overwrite=overwrite)
        digest = sha256_file(target)
        record = {
            "id": item["id"],
            "shot_id": item["shot_id"],
            "timestamp": float(item["timestamp"]),
            "role": item["role"],
            "caption_zh": item["caption_zh"],
            "caption_en": item["caption_en"],
            "path": str(target),
            "sha256": digest,
        }
        records.append(record)
        title = f"{item['id']} | {item['shot_id']} | {time_text(item['timestamp'], places)}s | {item['role']}"
        alt = f"{item['caption_zh']} / {item['caption_en']}"
        gallery.extend([f"## {title}", "", f"![{alt}](evidence_frames/{quote(filename, safe='')})", ""])
    _write_output_text(root / "evidence_gallery.md", "\n".join(gallery).rstrip() + "\n",
                       expected_dir=root, overwrite=overwrite)
    _write_output_text(root / "visual_evidence.json",
                       json.dumps(records, ensure_ascii=False, indent=2) + "\n",
                       expected_dir=root, overwrite=overwrite)
    return records


def bind_labeled_slots(data: dict, mode: str) -> dict:
    """Resolve only whole labeled conditioning IDs, never words inside a caption."""
    ids = {item["id"] for item in data["visual_evidence"]}
    fields = ("opening_frame", "ending_frame") if mode == "flf2v" else ("opening_frame",)
    shots = [shot.copy() for shot in data["shots"]]
    for shot in shots:
        for field in fields:
            value = shot[field].strip()
            match = _LABELED_SLOT.fullmatch(value)
            if not match:
                continue
            if value in ids:
                shot[field] = BoundEvidenceId(value)
                continue
            pin = match[1]
            without_period = pin[:-1].rstrip() if pin.endswith(("。", ".")) else pin
            bare = _unwrap_quotes(without_period) if not without_period.startswith("<") else without_period
            for candidate in (pin, without_period, bare):
                if candidate in ids:
                    shot[field] = BoundEvidenceId(candidate)
                    break
            else:
                if re.fullmatch(r"E\d+", bare):
                    raise ValueError(f"{shot['id']}.{field}: unknown evidence ID {bare}")
    return dict(data, shots=shots)


def select_keyframes(
    data: dict, mode: str, captions: dict[str, list[EvidenceCaption]],
) -> dict[str, tuple[str, str | None]]:
    """Bind every requested slot before writing files; never replace an explicit choice."""
    if mode not in {"i2v", "flf2v"}:
        return {}
    by_shot: dict[str, list[dict]] = {}
    by_id = {item["id"]: item for item in data["visual_evidence"]}
    for item in data["visual_evidence"]:
        by_shot.setdefault(item["shot_id"], []).append(item)
    all_entries = [item for group in captions.values() for item in group]
    choices = {}
    for shot in data["shots"]:
        shot_id = shot["id"]
        frames = by_shot.get(shot_id, [])
        if not frames:
            raise ValueError(f"{shot_id}: {mode} needs keyframe evidence for each shot")
        order_error = f"{shot_id}: flf2v needs two frames with first_timestamp < last_timestamp"
        if mode == "flf2v" and len(frames) < 2:
            raise ValueError(order_error)
        entries = captions[shot_id]

        def select(role: str) -> dict:
            field = f"{role}_frame"
            _, refs = _frame_text_and_references(shot[field], all_entries)
            if refs:
                if len(refs) == 1 and (match := _matching_evidence(refs[0], entries)):
                    return by_id[match.identifier]
                raise ValueError(f"{shot_id}.{field} must resolve to one evidence item in this shot")
            # Display-only sheets may share a timestamp with a clean endpoint.
            candidates = [frame for frame in frames if frame["role"] == role]
            if len(candidates) != 1:
                hint = "pin one by ID" if candidates else f"supply a clean frame with role '{role}'"
                raise ValueError(f"{shot_id}.{field}: found {len(candidates)} {role} frames; {hint}")
            return candidates[0]

        first = select("opening")
        last = select("ending") if mode == "flf2v" else None
        if last is not None and last["timestamp"] <= first["timestamp"]:
            raise ValueError(order_error)
        for role, item in (("opening", first), ("ending", last)):
            if item is not None and item["role"] != role:
                raise ValueError(f"{shot_id}.{role}_frame: {item['id']} has role {item['role']!r}; "
                                 f"select a clean '{role}' frame in this shot")
        choices[shot_id] = (first["id"], last["id"] if last else None)
    return choices


def check_conditioning_files(
    data: dict, planned: dict[str, tuple[Path, str]], choices: dict[str, tuple[str, str | None]],
) -> None:
    """A second ID cannot promote a display-only file to a conditioning image."""
    display = [item for item in data["visual_evidence"]
               if item["role"].strip().casefold() in {"contact_sheet", "extraction_only"}]
    for shot_id, pair in choices.items():
        for role, identifier in zip(("opening", "ending"), pair):
            if identifier is None:
                continue
            source = planned[identifier][0]
            for item in display:
                if source.samefile(planned[item["id"]][0]):
                    raise ValueError(f"{shot_id}.{role}_frame: {identifier} shares a file with "
                                     f"{item['role']} {item['id']}; review the roles or supply a clean frame")


def export_keyframes(
    visual_evidence: list[dict], output_dir: Path, choices: dict[str, tuple[str, str | None]],
    planned: dict[str, tuple[Path, str]] | None = None, *, overwrite: bool = False,
) -> list[dict]:
    """Copy the preflighted evidence to per-shot conditioning assets."""
    if not choices:
        return []
    if planned is None:
        planned = {item["id"]: (Path(item["path"]), Path(item["path"]).name)
                   for item in visual_evidence}
    entries = plan_keyframes(planned, choices)
    root = _output_root(output_dir, create=True)
    keyframes_dir = _ensure_child_dir(root, "keyframes", create=True)
    targets = {}
    for entry in entries:
        raw = root / "keyframes" / entry["filename"]
        targets[(entry["shot_id"], entry["role"])] = raw
        _checked_output_target(raw, keyframes_dir, overwrite=overwrite)
    by_id = {item["id"]: item for item in visual_evidence}
    exported: list[dict] = []
    for shot_id, (first_id, last_id) in choices.items():
        first = by_id[first_id]
        first_src = Path(first["path"])
        first_dst = _copy_output_file(first_src, targets[(shot_id, "first")],
                                      expected_dir=keyframes_dir, overwrite=overwrite)
        entry: dict = {
            "shot_id": shot_id,
            "first_frame": str(first_dst),
            "first_timestamp": first["timestamp"],
            "first_sha256": sha256_file(first_dst),
        }
        if last_id is not None:
            last = by_id[last_id]
            last_src = Path(last["path"])
            last_dst = _copy_output_file(last_src, targets[(shot_id, "last")],
                                         expected_dir=keyframes_dir, overwrite=overwrite)
            entry.update({
                "last_frame": str(last_dst),
                "last_timestamp": last["timestamp"],
                "last_sha256": sha256_file(last_dst),
            })
        exported.append(entry)
    return exported


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--target", choices=TARGETS, default="generic")
    parser.add_argument("--mode", choices=MODES, default=None, help="Generation mode: t2v (default), i2v, or flf2v")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true",
                        help="Replace matching outputs only; use a fresh directory if old assets would remain")
    args = parser.parse_args()

    spec_path = args.spec.resolve()
    data = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    errors = validate(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    mode = args.mode or data.get("intent", {}).get("generation_mode") or "t2v"
    ratio = (h3_text_ratio(data["source"]) if args.target == "h3" and mode == "t2v"
             else aspect_ratio(data["source"]))
    if args.output_dir.is_symlink():
        raise ValueError(f"refusing symbolic link output directory: {args.output_dir}")
    output_dir = args.output_dir.resolve()
    if output_dir.exists() and not output_dir.is_dir():
        parser.error(f"output path is not a directory: {output_dir}")
    if output_dir.exists() and any(output_dir.iterdir()) and not args.overwrite:
        parser.error(f"output directory is not empty: {output_dir}; use --overwrite deliberately")
    if args.target != "h3" and mode in {"i2v", "flf2v"}:
        data = bind_labeled_slots(data, mode)
    captions = build_evidence_caption_map(data)
    choices = select_keyframes(data, mode, captions)
    planned = plan_evidence(data)
    keyframe_entries = plan_keyframes(planned, choices)
    check_conditioning_files(data, planned, choices)

    profile_path = Path(__file__).resolve().parent.parent / "references" / "model_profiles.json"
    profiles = json.loads(profile_path.read_text(encoding="utf-8"))
    profile = profiles[args.target]

    chinese_positive = compile_chinese_positive(data, mode=mode, captions=captions)
    chinese_negative_raw = negative_text(data["negative_constraints"]).strip()
    chinese_negative = (chinese_negative_raw + "\n") if chinese_negative_raw else ""

    english_positive = data["english_prompt"]["positive"].strip() + "\n"
    english_negative_raw = data["english_prompt"].get("negative", "").strip()
    english_negative = (english_negative_raw + "\n") if english_negative_raw else ""

    chinese_sections = [("中文正面提示词", chinese_positive)]
    if chinese_negative:
        chinese_sections.append(("中文负面提示词", chinese_negative))
    english_sections = [("English Positive Prompt", english_positive)]
    if english_negative:
        english_sections.append(("English Negative Prompt", english_negative))

    chinese_bundle = language_prompt(chinese_sections)
    english_bundle = language_prompt(english_sections)
    native, native_warning = native_prompt(data, args.target, profile, chinese_positive, english_positive, mode)

    if args.overwrite:
        check_overwrite_layout(output_dir, planned, choices, bool(chinese_negative))
    root_names = ["prompt_zh.txt", "prompt_en.txt", "prompt_native.txt", "timeline.md",
                  "evidence_gallery.md", "visual_evidence.json", "generation_spec.json",
                  "generation_plan.json", "reproducibility.json"]
    if chinese_negative:
        root_names.append("negative_prompt.txt")
    check_output_tree(output_dir, planned, keyframe_entries, tuple(root_names),
                      overwrite=args.overwrite)
    output_dir.mkdir(parents=True, exist_ok=True)
    root = _output_root(output_dir, create=True)
    visual_evidence = compile_visual_evidence(data, root, planned, overwrite=args.overwrite)
    keyframes = export_keyframes(visual_evidence, root, choices, planned, overwrite=args.overwrite)
    _write_output_text(root / "prompt_zh.txt", chinese_bundle,
                       expected_dir=root, overwrite=args.overwrite)
    _write_output_text(root / "prompt_en.txt", english_bundle,
                       expected_dir=root, overwrite=args.overwrite)
    _write_output_text(root / "prompt_native.txt", native,
                       expected_dir=root, overwrite=args.overwrite)
    if chinese_negative:
        _write_output_text(root / "negative_prompt.txt", chinese_negative,
                           expected_dir=root, overwrite=args.overwrite)
    _write_output_text(root / "timeline.md", timeline_markdown(data, captions=captions),
                       expected_dir=root, overwrite=args.overwrite)

    spec_copy = root / "generation_spec.json"
    if spec_copy.resolve() != spec_path:
        _copy_output_file(spec_path, spec_copy, expected_dir=root, overwrite=args.overwrite)

    plan = {
        "target": args.target,
        "generation_mode": mode,
        "task_mode": data.get("intent", {}).get("task_mode", "recreate"),
        "content_policy": data.get("intent", {}).get("content_policy"),
        "supports_negative_prompt": bool(profile.get("supports_negative_prompt", True)),
        "negative_prompt_mode": (
            "separate_negative_prompt"
            if profile.get("supports_negative_prompt", True)
            else "positive_constraints_recommended"
        ),
        "profile_version": profiles["profile_version"],
        "profile": profile,
        "duration_seconds": data["source"]["duration_seconds"],
        "aspect_ratio": ratio,
        "keyframes": keyframes,
        "native_prompt_warning": native_warning,
        "execution_parameters": data.get("execution_parameters", {}).get(args.target, {}),
    }
    _write_output_text(root / "generation_plan.json",
                       json.dumps(plan, ensure_ascii=False, indent=2) + "\n",
                       expected_dir=root, overwrite=args.overwrite)

    manifest = {
        "manifest_version": "1.1",
        "duration_seconds": plan["duration_seconds"],
        "aspect_ratio": plan["aspect_ratio"],
        "source_sha256": data["source"]["sha256"],
        "spec_sha256": hashlib.sha256(spec_path.read_bytes()).hexdigest(),
        "generation_mode": mode,
        "prompt_zh_bundle_sha256": sha256_text(chinese_bundle),
        "prompt_en_bundle_sha256": sha256_text(english_bundle),
        "prompt_zh_positive_sha256": sha256_text(chinese_positive),
        "prompt_zh_negative_sha256": sha256_text(chinese_negative) if chinese_negative else None,
        "prompt_en_positive_sha256": sha256_text(english_positive),
        "prompt_en_negative_sha256": sha256_text(english_negative) if english_negative else None,
        "prompt_zh_sha256": sha256_text(chinese_positive),
        "prompt_native_sha256": sha256_text(native),
        "visual_evidence": [
            {"id": item["id"], "shot_id": item["shot_id"], "timestamp": item["timestamp"], "sha256": item["sha256"]}
            for item in visual_evidence
        ],
        "keyframes": keyframes,
        "target": args.target,
        "profile_version": profiles["profile_version"],
        "uncertainties": data["uncertainties"],
    }
    _write_output_text(root / "reproducibility.json",
                       json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                       expected_dir=root, overwrite=args.overwrite)
    print(root)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
