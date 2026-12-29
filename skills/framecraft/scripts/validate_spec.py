"""Lightweight, standard-library-only checks for Framecraft Director Core vNext specs.

The optional enhanced runtime performs mechanical checks on SceneSpec, ShotSpec,
SequenceSpec and reference bindings without deciding aesthetics or adding style preferences.

Public API (all return a JSON-serializable report dict):
    validate_scene(data, source=None)
    validate_shot(data, source=None)
    validate_sequence(data, source=None)
    validate_reference(data, source=None)
    validate_document(kind, data, source=None)

Report shape:
    {"valid": bool, "error_count": int, "warning_count": int,
     "errors": [...], "warnings": [...], "diagnostics": [...]}

Each diagnostic has: code, severity ("error" | "warning"), path, message
(and optionally source / kind / extra details).

Checks:
  1. Action relation completeness - transfer / delivery / pinch-like actions
     that use an instrument or declare a transfer intent must name the actor,
     the object and the destination; explicit transfer / pick-up / delivery
     actions must also name the source (or declare an offscreen / omitted
     source). Simple non-transfer actions do not trigger errors. Escape hatch
     for a genuinely non-transfer action that mentions an instrument: set kind
     to a non-transfer kind (e.g. "hold", "gesture", "posture", "expression",
     "look"), or set "transfer": false. Intentional actor omission can be
     declared with actor_omitted: true (or equivalent); an offscreen source can
     be declared with source_omitted: true, source_offscreen: true, or
     source: "offscreen".
  2. Scale / visibility conflict - wide / extreme_wide framing coupled with
     viewer_discovery or visible_actions depending on tiny facial or fingertip
     detail, without a declared auxiliary readability mechanism, produces an
     explanatory warning (not an error).
  3. Lock protection - immutable locks (immutable: true) may not be overridden
     by entries in "overrides" or "modifications" with a different value.
  4. Required text and reference binding - blank required_text entries are
     errors; references claiming identity binding while verified_attached is
     not true produce an unverified warning.
  5. Explicit support conflict (ACTION_SUPPORT_CONFLICT) - an object is
     explicitly declared both supported/sliding on a support and off that
     same support relation in the same instant. Different explicit instants
     and a named current bearer distinct from a released original support
     surface (e.g. support: "right_hand" + contact_state: "lifted_off_table")
     are not mixed.
  6. Explicit crop conflict (FRAME_REQUIRED_PART_CROPPED) - the same person's
     same body part appears in both required_visible_parts and excluded_parts.
     Shot size never implies a body-part requirement or ban.
  7. Single-face surface reader conflict (SURFACE_READER_CONFLICT) - a
     one-sided readable surface is required to be read by an observer who is
     explicitly on its back face. Explicit front views and non-readers pass.
  8. Handedness binding conflict (EFFECTOR_BINDING_CONFLICT) - one action and
     actor carry mutually exclusive left/right effector records. effector_side
     and projected_side are independent; no global left-right mapping is used.

  9. Sequence-only checks compare declared boundary facts, cut motivations,
     explicit attachment contradictions and split-edit event spans. See
     references/sequence-checks.md for the optional structured vocabulary.

CLI:
    python validate_spec.py --scene scene.json --shot shot.json --json
    python validate_spec.py --sequence sequence.json
    python validate_spec.py --reference reference.json --json
Exit codes: 0 = no errors (warnings allowed), 1 = validation errors,
2 = usage / IO / JSON decoding error.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
import re
import sys
from pathlib import Path

ERROR = "error"
WARNING = "warning"

SOURCE_VALUES = (
    "user_explicit",
    "user_reference",
    "confirmed_canon",
    "director_inference",
    "platform_adaptation",
    "unconfirmed_assumption",
)

FAILURE_CATEGORIES = (
    "INTENT",
    "DIRECTION",
    "RELATION",
    "VISIBILITY",
    "PERFORMANCE",
    "COMPILATION",
    "BINDING",
    "RENDER",
    "CONTINUITY",
    "EDITING",
    "PREFERENCE",
)

_MISSING = object()

IDENTITY_ROLES = {"identity", "character_identity", "character-identity", "face_identity", "face"}
IDENTITY_CLAIM_KEYS = (
    "claims_identity_binding",
    "binds_identity",
    "identity_binding",
    "claims_identity",
)

TRANSFER_KINDS = {
    "transfer",
    "deliver",
    "delivery",
    "handover",
    "hand_over",
    "hand_off",
    "handoff",
    "give",
    "offer",
    "pass",
    "pinch",
    "pinch_transfer",
    "pick",
    "pick_up",
    "pickup",
    "place",
    "put",
    "feed",
    "serve",
    "ladle",
    "scoop",
    "dip",
    "conceal",
    "hide",
    "stow",
    "stash",
    "retrieve",
    "fetch",
    "withdraw",
    "extract",
    "pour",
    "exchange",
    "receive",
    "hand",
}

NON_TRANSFER_KINDS = {
    "gesture",
    "posture",
    "pose",
    "locomotion",
    "walk",
    "run",
    "still",
    "static",
    "idle",
    "expression",
    "look",
    "gaze",
    "contact",
    "hold",
    "grip",
    "grasp",
    "release",
    "release_aftermath",
    "settled",
    "aftermath",
    "ambient",
    "other",
    "none",
    "non_transfer",
}

TRANSFER_FLAG_KEYS = ("transfer", "is_transfer", "transfer_intent", "is_transfer_action")
# Explicit transfer / pick-up / delivery kinds whose starting point must be
# named (or explicitly marked offscreen / omitted). Placement-like or
# concealment actions can legitimately rely on destination and phase alone
# (e.g. slipping a paper already on the lap into a pocket).
SOURCE_REQUIRED_KINDS = {
    "transfer",
    "deliver",
    "delivery",
    "handover",
    "hand_over",
    "hand_off",
    "handoff",
    "give",
    "offer",
    "pass",
    "hand",
    "pinch",
    "pinch_transfer",
    "pick",
    "pick_up",
    "pickup",
    "retrieve",
    "fetch",
    "withdraw",
    "extract",
    "exchange",
    "receive",
    "pour",
    "ladle",
    "scoop",
    "dip",
    "serve",
    "feed",
}

ACTOR_OMISSION_KEYS = (
    "actor_omitted",
    "actor_unspecified",
    "omit_actor",
    "subject_omitted",
    "actor_not_applicable",
)

SOURCE_OMISSION_KEYS = (
    "source_omitted",
    "source_unspecified",
    "omit_source",
    "source_offscreen",
    "offscreen_source",
    "source_not_applicable",
)

OMISSION_TRUE_VALUES = {"true", "yes", "1", "omitted", "unspecified", "intentional", "n/a", "not_applicable"}
OFFSCREEN_SOURCE_TOKENS = {
    "offscreen",
    "off_screen",
    "outside_frame",
    "out_of_frame",
    "画外",
    "画外来源",
}

TRANSFER_INTENT_PATTERN_EN = re.compile(
    r"\b(?:transfer(?:s|red|ring)?|deliver(?:s|ed|ing)?|"
    r"hand(?:s|ed|ing)?[\s_-]+(?:off|over)|handoff|"
    r"pass(?:es|ed|ing)?[\s_-]+to|give(?:s|n)?[\s_-]+to|giving[\s_-]+to|"
    r"offer(?:s|ed|ing)?[\s_-]+to|pinch(?:es|ed|ing)?|"
    r"scoop(?:s|ed|ing)?|ladle(?:s|d|ing)?|"
    r"conceal(?:s|ed|ing)?|hide(?:s|ing)?|hid(?:den)?|stow(?:s|ed|ing)?)\b",
    re.IGNORECASE,
)
# Chinese intent matching uses action-semantic phrases or explicit
# verb + object + direction/recipient structure instead of bare single
# characters; words like 文件夹, 夹克, 传递善意 must not trigger transfer.
TRANSFER_INTENT_PHRASES_ZH = (
    "夹起",
    "夹取",
    "夹到",
    "夹走",
    "夹给",
    "夹向",
    "夹菜",
    "递给",
    "递到",
    "递向",
    "递出",
    "递过",
    "递交",
    "递送",
    "移交",
    "传给",
    "转移",
    "藏进",
    "藏入",
    "放进",
    "放入",
    "盛给",
    "喂给",
    "喂到",
)
TRANSFER_INTENT_NON_ACTION_ZH = re.compile(
    r"(?:文件夹|名片夹|纸夹|票夹|证件夹|发夹|衣夹|耳夹|领带夹|夹克|夹子|夹层|夹缝|"
    r"传递|递增|递减|快递|放假|放松|放心|放送)"
)
TRANSFER_INTENT_PATTERN_ZH = re.compile(
    r"(?:递|夹|端|送|盛|舀|放|塞|藏)"
    r"(?:[一二两三四五六七八九十半几这那该每0-9]+|起|出|过|进|入|着|了)"
    r"[^，。；、,.;\s]{0,8}(?:给|到|向|进|入)"
)

WIDE_SHOT_SIZES = {
    "wide",
    "extreme_wide",
    "wide_shot",
    "extreme_wide_shot",
    "long",
    "long_shot",
    "extreme_long",
    "extreme_long_shot",
    "establishing",
    "establishing_shot",
    "full",
    "full_shot",
    "全景",
    "远景",
    "大远景",
    "全景镜头",
    "远景镜头",
    "大远景镜头",
}

FINE_DETAIL_PATTERNS = (
    ("micro_expression", re.compile(r"微表情|micro[-_ ]?expression", re.IGNORECASE)),
    ("pupil", re.compile(r"瞳孔|\bpupils?\b", re.IGNORECASE)),
    ("eyelid", re.compile(r"眼睑|\beyelids?\b", re.IGNORECASE)),
    ("eyelash", re.compile(r"睫毛|\b(?:eye)?lash(?:es)?\b", re.IGNORECASE)),
    (
        "mouth_corner",
        re.compile(
            r"嘴角|corner of (?:the )?mouth|lip (?:corner|quiver|trembl)",
            re.IGNORECASE,
        ),
    ),
    (
        "eyebrow",
        re.compile(
            r"眉毛|眉梢|眉头|\beyebrows?\s+(?:twitch|raise|knit)|raised eyebrow",
            re.IGNORECASE,
        ),
    ),
    (
        "lip",
        re.compile(
            r"嘴唇|唇部|下唇|\blips?\s+(?:trembl|quiver|part|press)",
            re.IGNORECASE,
        ),
    ),
    (
        "jaw_chin",
        re.compile(
            r"下颌|下巴|\bchin\s+trembl|\bjaw\s+(?:clench|tighten|trembl)",
            re.IGNORECASE,
        ),
    ),
    (
        "swallow_throat",
        re.compile(
            r"吞咽|喉结|\bswallow(?:ing)?\b|adam'?s apple|throat (?:bob|movement|ripple)",
            re.IGNORECASE,
        ),
    ),
    (
        "tear",
        re.compile(
            r"泪光|泪水|泪珠|眼眶.*(?:湿|红)|\btears?\b(?=\s|$|[,.;])",
            re.IGNORECASE,
        ),
    ),
    (
        "fingertip",
        re.compile(
            r"指尖|指节|指甲|手指(?:微|轻|颤|停|悬|缩|收|缓慢|细微)?|"
            r"\bfingertips?\b|\bfinger\s?tips?\b|\bknuckles?\b|\bfingernails?\b|"
            r"\btrembling fingers?\b|\bfingers?\s+(?:trembl|hover|pause|curl|twitch|quiver)",
            re.IGNORECASE,
        ),
    ),
    (
        "fine_detail_marker",
        re.compile(r"\bfine[-_ ]?detail\b|\bmicro[-_ ]?detail\b|极细微|极其细微|肉眼难辨", re.IGNORECASE),
    ),
)

DETAIL_MARKER_KEYS = {
    "detail_level",
    "detail_scale",
    "required_detail",
    "required_detail_level",
    "readability_level",
    "micro_detail",
}
DETAIL_MARKER_VALUES = {
    "micro",
    "fine",
    "fingertip",
    "micro_expression",
    "extreme_fine",
    "tiny",
    "极细微",
    "细微",
}

AUXILIARY_READABILITY_KEYS = (
    "auxiliary_readability",
    "readability_mechanism",
    "auxiliary_mechanisms",
    "detail_inset",
    "inset_detail",
    "detail_insert",
)


# ---------------------------------------------------------------------------
# Small helpers


def _diag(code, severity, path, message, **extra):
    item = {
        "code": code,
        "severity": severity,
        "path": path,
        "message": message,
    }
    for key, value in extra.items():
        if value is not None:
            item[key] = value
    return item


def _present(value):
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) > 0
    return True


def _json_values_equal(first, second):
    """Compare JSON-like values without Python's True == 1 / False == 0."""
    if isinstance(first, bool) or isinstance(second, bool):
        return isinstance(first, bool) and isinstance(second, bool) and first is second
    if first is None or second is None:
        return first is None and second is None
    if isinstance(first, (int, float)) and isinstance(second, (int, float)):
        return first == second
    if isinstance(first, str) and isinstance(second, str):
        return first == second
    if isinstance(first, list) and isinstance(second, list):
        return len(first) == len(second) and all(
            _json_values_equal(a, b) for a, b in zip(first, second)
        )
    if isinstance(first, dict) and isinstance(second, dict):
        return set(first) == set(second) and all(
            _json_values_equal(first[key], second[key]) for key in first
        )
    return type(first) is type(second) and first == second


def _aux_present(value):
    if value is None or value is False:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) > 0
    return True


def _first_present(mapping, keys):
    for key in keys:
        if key in mapping and mapping[key] is not None:
            value = mapping[key]
            if isinstance(value, str):
                if value.strip():
                    return value.strip()
            elif _present(value):
                return value
    return None


def _normalize_token(value):
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\s\-]+", "_", value.strip().lower())


def _report(diagnostics, source=None, kind=None):
    if source is not None or kind is not None:
        items = []
        for diag in diagnostics:
            item = dict(diag)
            if source is not None:
                item["source"] = source
            if kind is not None:
                item["kind"] = kind
            items.append(item)
        diagnostics = items
    errors = [item for item in diagnostics if item["severity"] == ERROR]
    warnings = [item for item in diagnostics if item["severity"] == WARNING]
    return {
        "valid": not errors,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "diagnostics": diagnostics,
    }


def _walk_strings(node, base_path):
    if isinstance(node, str):
        yield base_path, node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from _walk_strings(value, f"{base_path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk_strings(value, f"{base_path}[{index}]")


def _walk_detail_markers(node, base_path):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in DETAIL_MARKER_KEYS and isinstance(value, str):
                if value.strip().lower() in DETAIL_MARKER_VALUES:
                    yield f"{base_path}.{key}", value
            yield from _walk_detail_markers(value, f"{base_path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk_detail_markers(value, f"{base_path}[{index}]")


def _has_auxiliary_readability(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in AUXILIARY_READABILITY_KEYS and _aux_present(value):
                return True
            if isinstance(value, (dict, list)) and _has_auxiliary_readability(value):
                return True
    elif isinstance(node, list):
        for value in node:
            if isinstance(value, (dict, list)) and _has_auxiliary_readability(value):
                return True
    return False


# ---------------------------------------------------------------------------
# Locks / overrides


def _check_locks(data, path):
    diagnostics = []
    locks = data.get("locks")
    if locks is None:
        return diagnostics

    lock_items = []
    if isinstance(locks, list):
        lock_items = list(locks)
    elif isinstance(locks, dict):
        for key, value in locks.items():
            if isinstance(value, dict):
                item = dict(value)
                item.setdefault("id", key)
                lock_items.append(item)
            else:
                diagnostics.append(
                    _diag(
                        "LOCKS_INVALID",
                        ERROR,
                        f"{path}.locks.{key}",
                        "锁定项必须是对象；请使用 {id, target, immutable, value} 结构。",
                    )
                )
    else:
        diagnostics.append(
            _diag("LOCKS_INVALID", ERROR, f"{path}.locks", "locks 必须是锁定项数组。")
        )
        return diagnostics

    immutable_locks = []
    for index, lock in enumerate(lock_items):
        lock_path = f"{path}.locks[{index}]"
        if not isinstance(lock, dict):
            diagnostics.append(
                _diag("LOCKS_INVALID", ERROR, lock_path, "锁定项必须是对象。")
            )
            continue
        if "immutable" in lock:
            is_immutable = lock.get("immutable") is True
        else:
            is_immutable = lock.get("locked") is True
        if not is_immutable:
            continue
        lock_id = _first_present(lock, ("id", "lock_id")) or f"lock[{index}]"
        target = _first_present(lock, ("target", "path", "field", "key"))
        if "value" in lock:
            value = lock.get("value")
        elif "locked_value" in lock:
            value = lock.get("locked_value")
        else:
            value = _MISSING
        immutable_locks.append((lock_id, target, value))

    if not immutable_locks:
        return diagnostics

    override_fields = ("overrides", "modifications")
    for field in override_fields:
        if field not in data or data[field] is None:
            continue
        container = data[field]
        entries = []
        if isinstance(container, list):
            for index, item in enumerate(container):
                if isinstance(item, str):
                    entries.append((f"{path}.{field}[{index}]", {"target": item}))
                elif isinstance(item, dict):
                    entries.append((f"{path}.{field}[{index}]", item))
                else:
                    diagnostics.append(
                        _diag(
                            "OVERRIDE_INVALID",
                            ERROR,
                            f"{path}.{field}[{index}]",
                            "修改项必须是对象或目标字符串。",
                        )
                    )
        elif isinstance(container, dict):
            for key, value in container.items():
                if isinstance(value, dict) and any(
                    name in value
                    for name in ("target", "path", "field", "key", "lock_id", "value", "new_value")
                ):
                    item = dict(value)
                    if "lock_id" in item:
                        item.setdefault("lock_id", key)
                    else:
                        item.setdefault("target", key)
                    entries.append((f"{path}.{field}.{key}", item))
                else:
                    entries.append(
                        (f"{path}.{field}.{key}", {"target": key, "value": value})
                    )
        else:
            diagnostics.append(
                _diag(
                    "OVERRIDE_INVALID",
                    ERROR,
                    f"{path}.{field}",
                    f"{field} 必须是修改项数组或映射。",
                )
            )
            continue

        for override_path, override in entries:
            override_lock_id = _first_present(override, ("lock_id", "lock"))
            override_target = _first_present(override, ("target", "path", "field", "key"))
            if "value" in override:
                override_value = override.get("value")
            elif "new_value" in override:
                override_value = override.get("new_value")
            elif "to" in override:
                override_value = override.get("to")
            else:
                override_value = _MISSING

            for lock_id, lock_target, lock_value in immutable_locks:
                matched = False
                if override_lock_id is not None and override_lock_id == lock_id:
                    matched = True
                elif override_target is not None and lock_target is not None and override_target == lock_target:
                    matched = True
                elif override_target is not None and override_target == lock_id:
                    matched = True
                if not matched:
                    continue
                if (
                    override_value is not _MISSING
                    and lock_value is not _MISSING
                    and _json_values_equal(override_value, lock_value)
                ):
                    continue
                diagnostics.append(
                    _diag(
                        "LOCK_OVERRIDE_CONFLICT",
                        ERROR,
                        override_path,
                        (
                            f"修改项试图覆盖不可变锁定项 {lock_id!r}"
                            f"（target={lock_target!r}）。用户锁定且 immutable=true 的决定"
                            "不能被自动覆盖；请保留锁定值，或先由用户显式解除/变更该锁定。"
                        ),
                        lock_id=lock_id,
                        lock_target=lock_target,
                    )
                )
    return diagnostics


# ---------------------------------------------------------------------------
# References


def _check_references(data, path, *, sequence=False, video=False):
    diagnostics = []
    references = data.get("references")
    if references is None:
        return diagnostics
    entries = []
    if isinstance(references, list):
        entries = [(f"{path}.references[{index}]", ref) for index, ref in enumerate(references)]
    elif isinstance(references, dict):
        for key, value in references.items():
            if isinstance(value, dict):
                item = dict(value)
                item.setdefault("reference_id", key)
                entries.append((f"{path}.references.{key}", item))
            else:
                entries.append((f"{path}.references.{key}", value))
    else:
        diagnostics.append(
            _diag("REFERENCES_INVALID", ERROR, f"{path}.references", "references 必须是参考绑定数组。")
        )
        return diagnostics

    for ref_path, ref in entries:
        if not isinstance(ref, dict):
            diagnostics.append(
                _diag("REFERENCE_INVALID", ERROR, ref_path, "参考绑定必须是对象。")
            )
            continue
        role = ref.get("role")
        role_norm = role.strip().lower() if isinstance(role, str) else ""
        claims_identity = any(ref.get(key) is True for key in IDENTITY_CLAIM_KEYS)
        if role_norm in IDENTITY_ROLES:
            claims_identity = True
        missing_attachment = (
            ref.get("verified_attached") is False
            or ref.get("grounding_status") == "missing_attachment"
        )
        if (sequence or video) and role_norm in ("first_frame", "last_frame"):
            flags = ("claims_frame_binding", "start_frame_bound", "end_frame_bound")
            _av_flags(ref, ref_path, (*flags, "verified_attached"), diagnostics)
            if missing_attachment and any(ref.get(k) is True for k in flags):
                diagnostics.append(_diag("FRAME_BINDING_UNATTACHED", ERROR, ref_path,
                                         "首尾帧承诺与附件缺失冲突，请核对实际提交。"))
                continue
        if sequence and ref.get("claims_identity_binding") is True and missing_attachment:
            diagnostics.append(_diag("SEQUENCE_IDENTITY_UNATTACHED", ERROR, ref_path,
                                     "本次无附件却承诺绑定身份，请核对实发材料或撤回承诺。"))
            continue
        if (
            sequence
            and ref.get("verified_attached") is True
            and ref.get("grounding_status") == "missing_attachment"
        ):
            diagnostics.append(
                _diag(
                    "SEQUENCE_REFERENCE_ATTACHMENT_CONFLICT",
                    ERROR,
                    ref_path,
                    "verified_attached=true 与 grounding_status=missing_attachment 互斥，请核对实际附件。",
                )
            )
            continue
        if claims_identity and ref.get("verified_attached") is not True:
            ref_id = _first_present(ref, ("reference_id", "id")) or "(未命名参考)"
            attached = ref.get("verified_attached")
            if attached is False:
                attached_text = "false"
            elif attached is None:
                attached_text = "缺失"
            else:
                attached_text = repr(attached)
            diagnostics.append(
                _diag(
                    "REFERENCE_UNVERIFIED_IDENTITY",
                    WARNING,
                    ref_path,
                    (
                        f"参考 {ref_id!r} 声称承担身份绑定（role={role!r}），但 verified_attached 为 "
                        f"{attached_text}；标记为未核验。仅有参考编号或文字姓名不能承诺跨镜身份稳定，"
                        "请在提交前核对实际附件绑定或降级为未核验假设。"
                    ),
                    reference_id=ref_id,
                )
            )
    return diagnostics


# ---------------------------------------------------------------------------
# Required text


def _check_required_text(container, path):
    diagnostics = []
    if not isinstance(container, dict) or "required_text" not in container:
        return diagnostics
    value = container["required_text"]
    entries = []
    if isinstance(value, str):
        entries = [(f"{path}.required_text", value)]
    elif isinstance(value, list):
        entries = [
            (f"{path}.required_text[{index}]", item)
            for index, item in enumerate(value)
        ]
    elif isinstance(value, dict):
        entries = [(f"{path}.required_text", value)]
    elif value is None:
        entries = [(f"{path}.required_text", None)]
    else:
        diagnostics.append(
            _diag(
                "REQUIRED_TEXT_INVALID",
                ERROR,
                f"{path}.required_text",
                "required_text 必须是字符串、含 text 的对象或它们的数组。",
            )
        )
        return diagnostics

    for item_path, item in entries:
        if isinstance(item, str):
            if not item.strip():
                diagnostics.append(
                    _diag(
                        "REQUIRED_TEXT_EMPTY",
                        ERROR,
                        item_path,
                        "必填文本 required_text 为空字符串；必须写出确切原文，或移除该必填声明。",
                    )
                )
        elif isinstance(item, dict):
            if "text" in item:
                text = item.get("text")
            elif "content" in item:
                text = item.get("content")
            elif "value" in item:
                text = item.get("value")
            else:
                text = _MISSING
            if text is _MISSING:
                diagnostics.append(
                    _diag(
                        "REQUIRED_TEXT_EMPTY",
                        ERROR,
                        item_path,
                        "必填文本项缺少 text 字段或 text 为空。",
                    )
                )
            elif not isinstance(text, str):
                diagnostics.append(
                    _diag(
                        "REQUIRED_TEXT_INVALID",
                        ERROR,
                        f"{item_path}.text",
                        "必填文本 text 必须是字符串。",
                    )
                )
            elif not text.strip():
                diagnostics.append(
                    _diag(
                        "REQUIRED_TEXT_EMPTY",
                        ERROR,
                        f"{item_path}.text",
                        "必填文本 required_text 为空或仅含空白；必须写出确切原文，或移除该必填声明。",
                    )
                )
        else:
            diagnostics.append(
                _diag(
                    "REQUIRED_TEXT_INVALID",
                    ERROR,
                    item_path,
                    "必填文本项必须是字符串或含 text 的对象。",
                )
            )
    return diagnostics


# ---------------------------------------------------------------------------
# Action relations


def _intent_marks_transfer(value):
    """Match natural-language intent only with action-semantic phrases."""
    normalized = value.strip().lower()
    if not normalized:
        return False
    if normalized in TRANSFER_KINDS:
        return True
    if TRANSFER_INTENT_PATTERN_EN.search(normalized):
        return True
    masked_zh = TRANSFER_INTENT_NON_ACTION_ZH.sub("物", value)
    if any(phrase in masked_zh for phrase in TRANSFER_INTENT_PHRASES_ZH):
        return True
    return bool(TRANSFER_INTENT_PATTERN_ZH.search(masked_zh))


def _action_transfer_reason(action):
    """Return a human-readable reason if the action is transfer-like, else None."""
    kind = ""
    for key in ("kind", "action_type", "type", "relation", "relation_kind"):
        value = action.get(key)
        if isinstance(value, str) and value.strip():
            kind = _normalize_token(value)
            break

    flag_values = [action.get(key) for key in TRANSFER_FLAG_KEYS if key in action]
    explicit_transfer_flag = any(value is True for value in flag_values)
    explicit_non_transfer = any(value is False for value in flag_values)

    has_destination = _present(action.get("destination"))
    has_source = _present(action.get("source"))
    has_instrument = _present(action.get("instrument"))

    # Explicit flags and structured kinds take priority over free-text intent.
    if explicit_non_transfer and not explicit_transfer_flag:
        return None
    if explicit_transfer_flag:
        return "声明了转移/递送意图"
    if kind and kind in NON_TRANSFER_KINDS:
        return None
    if kind and kind in TRANSFER_KINDS:
        return f"动作类型 {kind} 属于转移/递送/夹取类"
    if has_destination or has_source:
        return "声明了来源 source 或落点 destination"
    for key in ("intent", "goal", "purpose"):
        value = action.get(key)
        if isinstance(value, str) and _intent_marks_transfer(value):
            return "声明了转移/递送意图"
    if has_instrument:
        return "使用了工具 instrument 并指向对象操作"
    return None


def _is_truthy_flag(value):
    if value is True:
        return True
    if isinstance(value, str):
        return _normalize_token(value) in {
            _normalize_token(item) for item in OMISSION_TRUE_VALUES
        }
    return False


def _action_kind(action):
    for key in ("kind", "action_type", "type", "relation", "relation_kind"):
        value = action.get(key)
        if isinstance(value, str) and value.strip():
            return _normalize_token(value)
    return ""


def _actor_intentionally_omitted(action):
    if any(_is_truthy_flag(action.get(key)) for key in ACTOR_OMISSION_KEYS):
        return True
    for key in ("actor", "subject"):
        value = action.get(key)
        if isinstance(value, str) and _normalize_token(value) in {
            "omitted",
            "unspecified",
            "not_applicable",
            "none",
        }:
            return True
    return False


def _source_is_offscreen_or_omitted(action):
    if any(_is_truthy_flag(action.get(key)) for key in SOURCE_OMISSION_KEYS):
        return True
    source = action.get("source")
    if isinstance(source, str):
        if _normalize_token(source) in OFFSCREEN_SOURCE_TOKENS:
            return True
    elif isinstance(source, dict):
        for key in ("kind", "type", "location", "visibility", "status"):
            value = source.get(key)
            if isinstance(value, str) and (
                _normalize_token(value) in OFFSCREEN_SOURCE_TOKENS
                or _normalize_token(value) in {"omitted", "unspecified", "not_applicable"}
            ):
                return True
        if source.get("omitted") is True or source.get("offscreen") is True:
            return True
    for key in ("source_visibility", "source_location", "source_origin"):
        value = action.get(key)
        if isinstance(value, str) and _normalize_token(value) in OFFSCREEN_SOURCE_TOKENS:
            return True
    return False


def _action_requires_source(action, kind):
    if any(action.get(key) is True for key in TRANSFER_FLAG_KEYS):
        return True
    if kind in SOURCE_REQUIRED_KINDS:
        return True
    for key in ("intent", "goal", "purpose"):
        value = action.get(key)
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in SOURCE_REQUIRED_KINDS:
                return True
    return False


def _check_actions(data, path):
    diagnostics = []
    actions = data.get("visible_actions")
    if actions is None:
        return diagnostics
    if not isinstance(actions, list):
        diagnostics.append(
            _diag("VISIBLE_ACTIONS_INVALID", ERROR, f"{path}.visible_actions", "visible_actions 必须是动作数组。")
        )
        return diagnostics

    for index, action in enumerate(actions):
        action_path = f"{path}.visible_actions[{index}]"
        if not isinstance(action, dict):
            diagnostics.append(
                _diag("ACTION_INVALID", ERROR, action_path, "动作项必须是对象。")
            )
            continue
        # Action-level schema fields are checked for every action, including
        # simple non-transfer actions, with the full nested diagnostic path.
        diagnostics.extend(_check_required_text(action, action_path))
        diagnostics.extend(_check_frame_part_conflicts(action, action_path))
        diagnostics.extend(_check_surface_reader_conflicts(action, action_path))
        reason = _action_transfer_reason(action)
        if reason is None:
            continue

        actor = _first_present(action, ("actor",)) or "(未命名主体)"
        action_id = _first_present(action, ("id",))
        label = f"动作 {action_id!r}（actor={actor!r}）" if action_id else f"动作（actor={actor!r}）"

        if not _present(action.get("actor")) and not _actor_intentionally_omitted(action):
            diagnostics.append(
                _diag(
                    "ACTION_MISSING_ACTOR",
                    ERROR,
                    f"{action_path}.actor",
                    (
                        f"{label} 属于转移/递送/夹取类（{reason}），但缺少 actor（动作主体）。"
                        "无法确定谁发起这一动作；请补全 actor，或对有意省略主语的写法显式标注 "
                        "actor_omitted: true（及原因）；非转移的简单动作请标注 kind"
                        "（如 hold/gesture/posture/expression）或 transfer: false。"
                    ),
                    action_index=index,
                )
            )
        if not _present(action.get("object")):
            diagnostics.append(
                _diag(
                    "ACTION_MISSING_OBJECT",
                    ERROR,
                    f"{action_path}.object",
                    (
                        f"{label} 属于转移/递送/夹取类（{reason}），但缺少 object（动作作用的对象/受体）。"
                        "无法确定被操作或夹持的是什么；请补全 object，或对非转移的简单动作显式标注 "
                        "kind（如 hold/gesture/posture/expression）或 transfer: false。"
                    ),
                    action_index=index,
                )
            )
        if not _present(action.get("destination")):
            diagnostics.append(
                _diag(
                    "ACTION_MISSING_DESTINATION",
                    ERROR,
                    f"{action_path}.destination",
                    (
                        f"{label} 属于转移/递送/夹取类（{reason}），但缺少 destination（目标落点/归属）。"
                        "只写动作外观不足以确定对象去往谁或哪里；请补全 destination，或对非转移的简单动作"
                        "显式标注 kind（如 hold/gesture/posture/expression）或 transfer: false。"
                    ),
                    action_index=index,
                )
            )
        kind = _action_kind(action)
        if (
            _action_requires_source(action, kind)
            and not _present(action.get("source"))
            and not _source_is_offscreen_or_omitted(action)
        ):
            diagnostics.append(
                _diag(
                    "ACTION_MISSING_SOURCE",
                    ERROR,
                    f"{action_path}.source",
                    (
                        f"{label} 是明确的转移/拾取/递送动作（kind={kind or '未标注'}），但缺少 source"
                        "（物件出发的位置、持有者或承托面）。只写落点无法确定物件从哪里来；请补全 source，"
                        "若起点在画外则写 source: \"offscreen\"（或 source_omitted: true / "
                        "source_offscreen: true），或对非转移动作改标 kind/transfer: false。"
                    ),
                    action_index=index,
                )
            )
    return diagnostics


# ---------------------------------------------------------------------------
# Scale / visibility


def _collect_fine_details(shot):
    matches = []
    fields = []
    if "viewer_discovery" in shot:
        fields.append(("viewer_discovery", shot.get("viewer_discovery"), "$.viewer_discovery"))
    if "visible_actions" in shot:
        fields.append(("visible_actions", shot.get("visible_actions"), "$.visible_actions"))
    if "visual_priority" in shot:
        fields.append(("visual_priority", shot.get("visual_priority"), "$.visual_priority"))

    for field_name, value, base_path in fields:
        for string_path, text in _walk_strings(value, base_path):
            for label, pattern in FINE_DETAIL_PATTERNS:
                match = pattern.search(text)
                if match:
                    matches.append(
                        {
                            "field": field_name,
                            "path": string_path,
                            "detail": label,
                            "text": match.group(0),
                        }
                    )
        for marker_path, marker in _walk_detail_markers(value, base_path):
            matches.append(
                {
                    "field": field_name,
                    "path": marker_path,
                    "detail": "detail_marker",
                    "text": marker,
                }
            )
    return matches


def _check_scale_visibility(shot, path):
    diagnostics = []
    framing = shot.get("framing")
    shot_size_raw = None
    shot_size_path = f"{path}.framing.shot_size"
    if isinstance(framing, dict):
        shot_size_raw = framing.get("shot_size")
    elif framing is None and "shot_size" in shot:
        shot_size_raw = shot.get("shot_size")
        shot_size_path = f"{path}.shot_size"
    if not isinstance(shot_size_raw, str):
        return diagnostics
    shot_size = _normalize_token(shot_size_raw)
    if shot_size not in WIDE_SHOT_SIZES:
        return diagnostics

    matches = _collect_fine_details(shot)
    if not matches or _has_auxiliary_readability(shot):
        return diagnostics

    detail_summary = "、".join(
        f"{item['path']}={item['text']!r}" for item in matches[:4]
    )
    if len(matches) > 4:
        detail_summary += f" 等 {len(matches)} 处"
    diagnostics.append(
        _diag(
            "VISIBILITY_SCALE_CONFLICT",
            WARNING,
            shot_size_path,
            (
                f"framing.shot_size={shot_size_raw!r} 为远景/全景，但 viewer_discovery 或 "
                f"visible_actions 依赖极细微的面部/指尖等细节（{detail_summary}），且未声明辅助可读机制。"
                "这些细节在实际输出尺寸中通常无法稳定辨认；可改用轮廓、姿态、站位、距离等大尺度证据，"
                "或显式声明 framing.auxiliary_readability / readability_mechanism（如画中画特写），"
                "或调整景别/拆镜。此提示仅检查尺度可读性，不预设任何风格偏好。"
            ),
            shot_size=shot_size_raw,
            details=[item["detail"] for item in matches],
        )
    )
    return diagnostics


# ---------------------------------------------------------------------------
# Optional explicit-fact checks (Phase 1.6)
#
# These checks only inspect contradictions that are explicitly written in
# structured fields. Missing evidence never produces a diagnostic, and shot
# size / style words are never used to infer body parts, handedness or physics.


def _ref_norm(value):
    label = ""
    if isinstance(value, str):
        label = value.strip()
    elif isinstance(value, dict):
        for key in ("id", "name", "label", "entity", "value"):
            item = value.get(key)
            if isinstance(item, str) and item.strip():
                label = item.strip()
                break
    if not label:
        return ""
    text = label.lower().replace("’", "'")
    text = re.sub(r"^the\s+", "", text)
    text = re.sub(r"'s$", "", text)
    text = re.sub(r"[\s\-]+", "_", text)
    return text.strip("_")


def _contains_state_token(norm, tokens):
    parts = set(norm.split("_"))
    for token in tokens:
        if "_" in token:
            if token in norm:
                return True
        elif token in parts:
            return True
    return False


_ON_SUPPORT_TOKENS = {
    "sliding",
    "slide",
    "sliding_along",
    "sliding_on",
    "sliding_over",
    "gliding",
    "resting",
    "rests",
    "rest_on",
    "supported",
    "supported_by",
    "bearing",
    "bearing_weight",
    "on_support",
    "on_surface",
    "touching_support",
    "in_contact_with_support",
    "leaning",
    "leaning_against",
}
_OFF_SUPPORT_TOKENS = {
    "airborne",
    "aloft",
    "in_air",
    "air",
    "floating",
    "hovering",
    "unsupported",
    "off_support",
    "off_surface",
    "lifted",
    "lifted_off",
    "lifted_clear",
    "picked_up",
    "raised_off",
    "separated_from_support",
    "detached_from_support",
    "no_support",
    "no_contact_with_support",
    "leaving_support",
    "left_support",
}
_ON_SUPPORT_ZH = ("贴面", "贴住", "贴紧", "贴地", "滑动", "滑行", "滑过", "承重", "支撑", "倚靠", "靠在", "搁在")
_OFF_SUPPORT_ZH_GENERIC = (
    "悬空",
    "腾空",
    "离地",
    "已脱离",
    "无支撑面",
    "离开支撑面",
    "脱离支撑面",
    "不接触支撑面",
    "未接触支撑面",
    "无支撑",
    "离开支撑",
    "脱离支撑",
    "不接触支撑",
    "未接触支撑",
)
_SUPPORT_GENERIC_TARGETS = {
    "*",
    "it",
    "support",
    "surface",
    "support_surface",
    "the_support",
    "the_surface",
    "支撑",
    "支撑面",
}
_SUPPORT_BOUNDARY_WORDS = (
    "but|and|while|yet|still|now|then|before|after|"
    "resting|rests|sliding|gliding|supported|leaning|touching|"
    "in|with|from|to|by|at|above|below|under|over|"
    "lifted|separated|detached|released|picked|raised|off|on"
)
_SUPPORT_TARGET_SEG = rf"(?!(?:{_SUPPORT_BOUNDARY_WORDS})(?:_|$))[a-z0-9]+"
_OFF_SUPPORT_SPECIFIC_RE = re.compile(
    r"(?:^|_)(?:lifted_off|separated_from|detached_from|released_from|"
    rf"picked_up_from|raised_off|off)_(?:(?:the|a|an)_)?({_SUPPORT_TARGET_SEG}(?:_{_SUPPORT_TARGET_SEG}){{0,2}})"
)
_ON_SUPPORT_SPECIFIC_RE = re.compile(
    r"(?:^|_)(?:sliding_on|sliding_along|sliding_over|gliding_on|"
    r"resting_on|rests_on|supported_by|leaning_against|touching|"
    rf"in_contact_with|on)_(?:(?:the|a|an)_)?({_SUPPORT_TARGET_SEG}(?:_{_SUPPORT_TARGET_SEG}){{0,2}})"
)
_OFF_SUPPORT_ZH_SPECIFIC_RE = re.compile(
    r"(?:已)?(?:离开|脱离|未接触|不接触)([^，。；、,.;\s]{1,12})"
)
_ZH_TRAILING_MEASURE_RE = re.compile(
    r"(?:约|大约|大概|仅|大概有|差不多)?[一二两三四五六七八九十百千万半几0-9\.]+(?:毫米|厘米|公分|分米|米|寸|指|步|cm|mm|m).*$"
)


def _support_state_is_empty(norm):
    return not norm or norm in {"none", "null", "n/a", "not_applicable", "unspecified"}


def _clean_support_target(raw_target):
    target = re.sub(r"^(?:the|a|an)_", "", raw_target.strip("_"))
    return target


def _extract_zh_off_support(raw):
    """Extract Chinese off-support targets, prioritizing specific released surfaces."""
    targets = set()
    masked = raw

    def replace_specific(match):
        suffix = _ZH_TRAILING_MEASURE_RE.sub("", match.group(1).strip()).strip()
        if suffix:
            norm_suffix = _ref_norm(suffix)
            if not norm_suffix or norm_suffix in _SUPPORT_GENERIC_TARGETS:
                targets.add("*")
            else:
                targets.add(norm_suffix)
        return " "

    masked = _OFF_SUPPORT_ZH_SPECIFIC_RE.sub(replace_specific, masked)
    for phrase in sorted(_OFF_SUPPORT_ZH_GENERIC, key=len, reverse=True):
        if phrase in masked:
            targets.add("*")
            masked = masked.replace(phrase, " ")
    return targets, masked


def _on_support_targets(norm, raw):
    targets = set()
    if not _support_state_is_empty(norm):
        work = norm

        def replace_specific(match):
            suffix = _clean_support_target(match.group(1))
            if not suffix or suffix in _SUPPORT_GENERIC_TARGETS:
                targets.add("*")
            else:
                targets.add(suffix)
            return "_"

        work = _ON_SUPPORT_SPECIFIC_RE.sub(replace_specific, work)
        parts = set(work.split("_"))
        for token in _ON_SUPPORT_TOKENS:
            if "_" in token:
                if re.search(r"(?:^|_)" + re.escape(token) + r"(?:_|$)", work):
                    targets.add("*")
            elif token in parts:
                targets.add("*")
    raw_text = raw if isinstance(raw, str) else ""
    if raw_text:
        _, masked = _extract_zh_off_support(raw_text)
        if any(token in masked for token in _ON_SUPPORT_ZH):
            targets.add("*")
    return targets


def _off_support_targets(norm, raw):
    targets = set()
    if not _support_state_is_empty(norm):
        work = norm

        def replace_specific(match):
            suffix = _clean_support_target(match.group(1))
            if not suffix or suffix in _SUPPORT_GENERIC_TARGETS:
                targets.add("*")
            else:
                targets.add(suffix)
            return "_"

        work = _OFF_SUPPORT_SPECIFIC_RE.sub(replace_specific, work)
        parts = set(work.split("_"))
        for token in _OFF_SUPPORT_TOKENS:
            if "_" in token:
                if re.search(r"(?:^|_)" + re.escape(token) + r"(?:_|$)", work):
                    targets.add("*")
            elif token in parts:
                targets.add("*")
    raw_text = raw if isinstance(raw, str) else ""
    if raw_text:
        zh_targets, _ = _extract_zh_off_support(raw_text)
        targets.update(zh_targets)
    return targets


def _support_targets_conflict(on_target, off_target):
    return on_target == "*" or off_target == "*" or on_target == off_target


def _action_instant_scope(action):
    for key in ("instant", "moment", "time", "at_instant", "selected_instant", "frame_time"):
        value = action.get(key)
        if isinstance(value, str) and value.strip():
            return _ref_norm(value)
    return None


def _scopes_compatible(first, second):
    if first is None or second is None:
        return True
    return first == second


def _support_assertions(action):
    on_targets = set()
    off_targets = set()
    support_label = ""
    if "support" in action:
        raw = action.get("support")
        if raw is not None:
            label = _entity_label(raw)
            if label:
                norm = _ref_norm(label)
                offs = _off_support_targets(norm, label)
                if offs:
                    off_targets.update(offs)
                else:
                    support_label = label
                    on_targets.add(norm or "*")
    for key in ("contact_state", "contact", "support_state", "support_relation", "weight_state", "rest_state"):
        raw = action.get(key)
        if not isinstance(raw, str) or not raw.strip():
            continue
        norm = _ref_norm(raw)
        if _support_state_is_empty(norm):
            continue
        on_targets.update(_on_support_targets(norm, raw))
        off_targets.update(_off_support_targets(norm, raw))
    return on_targets, off_targets, support_label


def _entity_label(value):
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for key in ("id", "name", "label", "entity", "value"):
            item = value.get(key)
            if isinstance(item, str) and item.strip():
                return item.strip()
    return ""


def _check_action_support_conflicts(shot, path):
    diagnostics = []
    actions = shot.get("visible_actions")
    if not isinstance(actions, list):
        return diagnostics
    by_object = {}
    single_conflict_objects = set()
    for index, action in enumerate(actions):
        if not isinstance(action, dict):
            continue
        action_path = f"{path}.visible_actions[{index}]"
        on_targets, off_targets, support_label = _support_assertions(action)
        if not on_targets and not off_targets:
            continue
        object_key = _ref_norm(action.get("object")) or _ref_norm(action.get("instrument"))
        conflicting_pairs = [
            (on_target, off_target)
            for on_target in on_targets
            for off_target in off_targets
            if _support_targets_conflict(on_target, off_target)
        ]
        if conflicting_pairs:
            if object_key:
                single_conflict_objects.add(object_key)
            obj_label = _entity_label(action.get("object")) or _entity_label(action.get("instrument")) or "(未命名对象)"
            diagnostics.append(
                _diag(
                    "ACTION_SUPPORT_CONFLICT",
                    ERROR,
                    action_path,
                    (
                        f"动作对物件 {obj_label!r} 同时声明贴面/受支撑（support={support_label!r}）"
                        "与离开同一支撑关系，当前一刻的接触状态互斥。请只保留实际发生的一种承重状态，"
                        "或把不同状态分到不同时刻。"
                    ),
                    object=obj_label,
                )
            )
            continue
        if not object_key:
            continue
        by_object.setdefault(object_key, []).append(
            {
                "on_targets": on_targets,
                "off_targets": off_targets,
                "scope": _action_instant_scope(action),
                "path": action_path,
                "support": support_label,
                "object": _entity_label(action.get("object")) or _entity_label(action.get("instrument")),
            }
        )

    for object_key, records in by_object.items():
        if object_key in single_conflict_objects:
            continue
        emitted = False
        for first in records:
            if emitted:
                break
            for second in records:
                if first is second or not _scopes_compatible(first["scope"], second["scope"]):
                    continue
                if not any(
                    _support_targets_conflict(on_target, off_target)
                    for on_target in first["on_targets"]
                    for off_target in second["off_targets"]
                ):
                    continue
                obj_label = first["object"] or second["object"] or object_key
                support_text = f"（support={first['support']!r}）" if first["support"] else ""
                diagnostics.append(
                    _diag(
                        "ACTION_SUPPORT_CONFLICT",
                        ERROR,
                        second["path"],
                        (
                            f"同一瞬间对物件 {obj_label!r} 的承重状态互斥：一处声明贴面/受支撑{support_text}，"
                            f"另一处声明离开同一支撑关系（见 {first['path']}）。"
                            "请统一当前承重者与接触状态，或明确不同时刻。"
                        ),
                        object=obj_label,
                        counterpart_path=first["path"],
                    )
                )
                emitted = True
                break
    return diagnostics


_PART_PATTERNS = (
    ("whole_body", re.compile(r"全身|whole[\s_-]*body|full[\s_-]*body|entire[\s_-]*body|\bbody\b", re.IGNORECASE)),
    ("hair", re.compile(r"头发|发丝|\bhair\b", re.IGNORECASE)),
    ("head", re.compile(r"头部|头|\bhead\b", re.IGNORECASE)),
    ("face", re.compile(r"脸|面孔|\bface\b", re.IGNORECASE)),
    ("eyes", re.compile(r"眼睛|双眼|眼|\beyes?\b", re.IGNORECASE)),
    ("mouth", re.compile(r"嘴巴|嘴唇|嘴|\bmouth\b|\blips?\b", re.IGNORECASE)),
    ("ear", re.compile(r"耳朵|耳|\bears?\b", re.IGNORECASE)),
    ("neck", re.compile(r"脖子|颈部|颈|\bneck\b", re.IGNORECASE)),
    ("shoulder", re.compile(r"肩膀|肩|\bshoulders?\b", re.IGNORECASE)),
    ("chest", re.compile(r"胸口|胸|\bchest\b", re.IGNORECASE)),
    ("torso", re.compile(r"躯干|上半身|上身|\btorso\b|\bupper[\s_-]*body\b", re.IGNORECASE)),
    ("waist", re.compile(r"腰部|腰|\bwaist\b", re.IGNORECASE)),
    ("back", re.compile(r"后背|背部|背|\bback\b", re.IGNORECASE)),
    ("arm", re.compile(r"手臂|胳膊|前臂|上臂|\barms?\b|\bforearms?\b", re.IGNORECASE)),
    ("elbow", re.compile(r"手肘|肘部|肘|\belbows?\b", re.IGNORECASE)),
    ("wrist", re.compile(r"手腕|腕|\bwrists?\b", re.IGNORECASE)),
    (
        "hand",
        re.compile(
            r"手掌|双手|手(?!机|套|表|册|柄|链|包|提|续|法|段|艺|工|感|势|术)"
            r"|\bhands?\b|\bpalms?\b",
            re.IGNORECASE,
        ),
    ),
    ("finger", re.compile(r"手指|指头|\bfingers?\b", re.IGNORECASE)),
    ("leg", re.compile(r"腿|\blegs?\b", re.IGNORECASE)),
    ("knee", re.compile(r"膝盖|膝|\bknees?\b", re.IGNORECASE)),
    ("foot", re.compile(r"脚|\bfeet\b|\bfoot\b", re.IGNORECASE)),
    ("ankle", re.compile(r"脚踝|踝|\bankles?\b", re.IGNORECASE)),
    ("toe", re.compile(r"脚趾|\btoes?\b", re.IGNORECASE)),
    ("hip", re.compile(r"髋部|臀部|臀|\bhips?\b", re.IGNORECASE)),
)


def _parse_part_entry(entry, path):
    subject = ""
    explicit_side = None
    text = ""
    if isinstance(entry, str):
        text = entry.strip()
    elif isinstance(entry, dict):
        for key in ("actor", "subject", "character", "person", "owner", "entity", "who"):
            value = entry.get(key)
            label = _entity_label(value)
            if label:
                subject = _ref_norm(label)
                break
        for key in ("side", "laterality", "hand_side", "effector_side"):
            if key in entry:
                explicit_side = _handedness_from_value(entry.get(key))
                if explicit_side:
                    break
        chunks = []
        for key in ("part", "body_part", "region", "name", "value", "description", "target", "text"):
            value = entry.get(key)
            if isinstance(value, str) and value.strip():
                chunks.append(value.strip())
        text = " ".join(chunks)
    if not text:
        return None
    work = text
    possessive = re.match(r"^([^,，:：]{1,40}?)(?:'s|’s|的)\s*(.+)$", work)
    if possessive:
        if not subject:
            subject = _ref_norm(possessive.group(1))
        work = possessive.group(2)
    elif any(sep in work for sep in (":", "：")):
        sep = ":" if ":" in work else "："
        left, right = work.split(sep, 1)
        if not subject and left.strip() and not re.search(r"left|right|左|右", left, re.IGNORECASE):
            subject = _ref_norm(left)
            work = right
    # Normalize underscore/hyphen separators before side and part matching so
    # English forms such as left_hand and left hand behave identically.
    low = re.sub(r"[_\-]+", " ", work.lower())
    if explicit_side is not None:
        side = explicit_side
    elif re.search(r"\b(?:both|two)\b|双|两|左右", low):
        side = "both"
    else:
        has_left = bool(re.search(r"\bleft\b|左", low))
        has_right = bool(re.search(r"\bright\b|右", low))
        if has_left and has_right:
            side = "both"
        elif has_left:
            side = "left"
        elif has_right:
            side = "right"
        else:
            side = None
    matches = []
    for name, pattern in _PART_PATTERNS:
        for match in pattern.finditer(low):
            if match.end() > match.start():
                matches.append(
                    (match.end() - match.start(), match.start(), match.end(), name)
                )
    # Longest valid body-part phrase wins; overlapping shorter matches (for
    # example 手 inside 手腕/手指, or body inside upper body) are discarded.
    matches.sort(key=lambda item: (-item[0], item[1]))
    bases = set()
    occupied = []
    for _, start, end, name in matches:
        if any(start < used_end and end > used_start for used_start, used_end in occupied):
            continue
        occupied.append((start, end))
        bases.add(name)
    if not bases:
        return None
    return {"subject": subject, "side": side, "bases": bases, "text": text, "path": path}


def _part_entries(container, key, base_path):
    value = container.get(key)
    if value is None:
        return []
    if isinstance(value, str):
        entries = [(base_path, value)]
    elif isinstance(value, list):
        entries = [(f"{base_path}[{index}]", item) for index, item in enumerate(value)]
    elif isinstance(value, dict):
        entries = [(base_path, value)]
    else:
        return []
    parsed = []
    for item_path, item in entries:
        record = _parse_part_entry(item, item_path)
        if record is not None:
            parsed.append(record)
    return parsed


def _parts_conflict(required, excluded):
    if required["subject"] and excluded["subject"] and required["subject"] != excluded["subject"]:
        return False
    if not required["bases"] or not excluded["bases"]:
        return False
    if "whole_body" in required["bases"] or "whole_body" in excluded["bases"]:
        return True
    if not (required["bases"] & excluded["bases"]):
        return False
    if required["side"] in (None, "both") or excluded["side"] in (None, "both"):
        return True
    return required["side"] == excluded["side"]


def _check_frame_part_conflicts(shot, path):
    diagnostics = []
    framing = shot.get("framing")
    containers = []
    if isinstance(framing, dict):
        containers.append((framing, f"{path}.framing"))
    if "required_visible_parts" in shot or "excluded_parts" in shot:
        containers.append((shot, path))
    for container, base_path in containers:
        required = _part_entries(container, "required_visible_parts", f"{base_path}.required_visible_parts")
        excluded = _part_entries(container, "excluded_parts", f"{base_path}.excluded_parts")
        if not required or not excluded:
            continue
        for req in required:
            for exc in excluded:
                if not _parts_conflict(req, exc):
                    continue
                diagnostics.append(
                    _diag(
                        "FRAME_REQUIRED_PART_CROPPED",
                        ERROR,
                        exc["path"],
                        (
                            f"同一人物同一身体部位同时被列为必见与明确排除：必见项 {req['text']!r}"
                            f"（{req['path']}）与裁切/排除项 {exc['text']!r} 冲突。"
                            "请调整裁边、身体姿态或撤回不必要的限制；景别本身不推断任何强制入画部位。"
                        ),
                        required_path=req["path"],
                        excluded_path=exc["path"],
                    )
                )
    return diagnostics


_SURFACE_KEYS = (
    "surface",
    "surface_id",
    "carrier",
    "carrier_id",
    "readable_surface",
    "target",
    "object",
    "panel",
    "display",
    "item",
    "screen",
    "page",
)
_OBSERVER_KEYS = (
    "observer",
    "observed_by",
    "viewer",
    "reader",
    "character",
    "person",
    "who",
    "seen_by",
    "read_by",
)
_FACE_KEYS = (
    "visible_face",
    "visible_side",
    "readable_side",
    "seen_side",
    "view_side",
    "surface_side",
    "surface_facing",
    "face_seen",
    "face",
    "side",
    "facing",
    "viewer_sees",
    "surface_orientation",
)
_READER_KEYS = (
    "readers",
    "reader",
    "reader_id",
    "required_reader",
    "required_readers",
    "must_read_for",
    "must_read_by",
    "readable_by",
    "read_by",
    "audience",
    "needed_readers",
    "need_read",
    "for_reader",
)
_REQUIRED_FLAG_KEYS = (
    "must_read",
    "reads",
    "required_to_read",
    "read_required",
    "requires_reading",
    "needs_to_read",
    "required",
    "readable",
    "can_read",
)


def _reader_names(mapping):
    names = set()
    if not isinstance(mapping, dict):
        return names
    for key in _READER_KEYS:
        if key not in mapping:
            continue
        value = mapping.get(key)
        items = value if isinstance(value, list) else [value]
        for item in items:
            if isinstance(item, dict):
                label = _entity_label(item) or _entity_label(item.get("observer") or item.get("reader") or "")
            elif isinstance(item, str):
                label = item
            else:
                label = ""
            norm = _ref_norm(label)
            if norm:
                names.add(norm)
    return names


def _is_truthy_requirement(value):
    if value is True:
        return True
    if isinstance(value, int) and not isinstance(value, bool):
        return value == 1
    if isinstance(value, str):
        return _normalize_token(value) in {
            "true",
            "yes",
            "1",
            "required",
            "must",
            "must_read",
            "needed",
            "必读",
            "需要",
        }
    return False


def _classify_surface_face(value):
    if not isinstance(value, str) or not value.strip():
        return None
    norm = _ref_norm(value)
    parts = set(norm.split("_"))
    front = bool(
        parts & {
            "front",
            "frontside",
            "front_side",
            "front_surface",
            "front_face",
            "face_front",
            "readable",
            "readable_side",
            "readable_face",
            "display_side",
        }
    ) or any(token in norm for token in ("正面", "可读面", "正对", "toward_camera", "toward_viewer", "facing_camera", "toward_lens", "朝向镜头", "面对镜头"))
    back = bool(
        parts & {
            "back",
            "backside",
            "back_side",
            "back_surface",
            "back_face",
            "face_back",
            "rear",
            "reverse",
            "rear_side",
            "wrong_side",
            "away",
            "away_from_reader",
            "away_from_camera",
            "back_to_camera",
            "back_to_viewer",
        }
    ) or any(token in norm for token in ("背面", "反面", "背对", "背向", "背面朝外", "背对镜头"))
    if front and not back:
        return "front"
    if back and not front:
        return "back"
    return None


def _check_surface_reader_conflicts(shot, path):
    diagnostics = []
    visibility = shot.get("visibility")
    if not isinstance(visibility, dict) or "surface_views" not in visibility:
        return diagnostics
    base_path = f"{path}.visibility.surface_views"
    records = []

    def visit(node, node_path, surface=None, observer=None):
        if isinstance(node, list):
            for index, item in enumerate(node):
                visit(item, f"{node_path}[{index}]", surface, observer)
            return
        if not isinstance(node, dict):
            return
        observer_keys = set(_OBSERVER_KEYS) | set(_FACE_KEYS) | set(_READER_KEYS) | set(_REQUIRED_FLAG_KEYS)
        has_record_field = bool(observer_keys & set(node)) or any(
            key in node and isinstance(node.get(key), str) for key in _SURFACE_KEYS
        )
        if not has_record_field:
            for key, value in node.items():
                child_path = f"{node_path}.{key}"
                if isinstance(value, str) and surface is not None and observer is None:
                    face = _classify_surface_face(value)
                    if face == "back":
                        records.append(
                            {
                                "kind": "back_view",
                                "surface": surface,
                                "observer": _ref_norm(key),
                                "path": child_path,
                            }
                        )
                    continue
                if not isinstance(value, (dict, list)):
                    continue
                if surface is None:
                    visit(value, child_path, _ref_norm(key), observer)
                elif observer is None:
                    visit(value, child_path, surface, _ref_norm(key))
                else:
                    visit(value, child_path, surface, observer)
            return

        local_surface = surface
        for key in _SURFACE_KEYS:
            if key in node:
                label = _entity_label(node.get(key))
                if label:
                    local_surface = _ref_norm(label)
                    break
        local_observer = observer
        for key in _OBSERVER_KEYS:
            if key in node:
                value = node.get(key)
                if isinstance(value, dict):
                    value = value.get("id") or value.get("name") or value.get("observer")
                if isinstance(value, str) and value.strip():
                    local_observer = _ref_norm(value)
                    break
        face = None
        for key in _FACE_KEYS:
            if key in node:
                face = _classify_surface_face(node.get(key))
                if face:
                    break
        readers = _reader_names(node)
        for key in _REQUIRED_FLAG_KEYS:
            if key in node and _is_truthy_requirement(node.get(key)) and local_observer:
                readers.add(local_observer)
                break

        if face == "back" and local_observer:
            records.append(
                {
                    "kind": "back_view",
                    "surface": local_surface,
                    "observer": local_observer,
                    "path": node_path,
                }
            )
        for reader in sorted(readers):
            records.append(
                {
                    "kind": "requirement",
                    "surface": local_surface,
                    "reader": reader,
                    "path": node_path,
                }
            )

        for key in ("observers", "views", "viewers", "characters", "by_observer", "per_observer"):
            if key in node and isinstance(node[key], (dict, list)):
                sub = node[key]
                if isinstance(sub, list):
                    for index, item in enumerate(sub):
                        visit(item, f"{node_path}.{key}[{index}]", local_surface, None)
                else:
                    for sub_key, sub_value in sub.items():
                        if isinstance(sub_value, (dict, list)):
                            visit(sub_value, f"{node_path}.{key}.{sub_key}", local_surface, _ref_norm(sub_key))

    visit(visibility.get("surface_views"), base_path)

    required_pairs = []
    for record in records:
        if record["kind"] == "requirement":
            required_pairs.append((record["surface"], record["reader"], record["path"]))
    required_text = shot.get("required_text")
    if isinstance(required_text, list):
        for index, item in enumerate(required_text):
            if not isinstance(item, dict):
                continue
            readers = _reader_names(item)
            if not readers:
                continue
            carrier = ""
            for key in ("surface", "carrier", "placement", "object", "on", "target", "panel"):
                label = _entity_label(item.get(key))
                if label:
                    carrier = _ref_norm(label)
                    break
            if not carrier:
                continue
            for reader in sorted(readers):
                required_pairs.append((carrier, reader, f"{path}.required_text[{index}]"))
    elif isinstance(required_text, dict):
        readers = _reader_names(required_text)
        carrier = ""
        for key in ("surface", "carrier", "placement", "object", "on", "target", "panel"):
            label = _entity_label(required_text.get(key))
            if label:
                carrier = _ref_norm(label)
                break
        if readers and carrier:
            for reader in sorted(readers):
                required_pairs.append((carrier, reader, f"{path}.required_text"))

    camera_aliases = {"camera", "viewer", "audience", "lens", "摄影机", "相机", "镜头", "观众"}

    def observers_match(first, second):
        if not first or not second:
            return False
        if first == second:
            return True
        aliases = {first, second}
        if aliases & camera_aliases and aliases <= camera_aliases:
            return True
        return False

    # Pair each (surface, observer) reading requirement only with a back-face
    # view held by that same observer; another observer on the back face never
    # binds a different reader.
    emitted = set()
    back_views = [record for record in records if record["kind"] == "back_view"]
    for surface, reader, req_path in required_pairs:
        for back in back_views:
            if not observers_match(back["observer"], reader):
                continue
            back_surface = back.get("surface") or ""
            same_record = req_path == back["path"]
            if not same_record:
                if not (surface and back_surface and surface == back_surface):
                    continue
            elif surface and back_surface and surface != back_surface:
                continue
            key = (back_surface, reader, back["path"])
            if key in emitted:
                continue
            emitted.add(key)
            surface_label = back_surface or "(未命名载体)"
            diagnostics.append(
                _diag(
                    "SURFACE_READER_CONFLICT",
                    ERROR,
                    back["path"],
                    (
                        f"载体 {surface_label!r} 要求观察者 {reader!r} 读取"
                        f"（见 {req_path}），但该观察者在可见面记录中被明确放在背面。"
                        "单面载体不能同时正对镜头又背对必须读它的观察者；请改共享可读面的视点、"
                        "载体角度或撤回不必要的阅读要求。"
                    ),
                    surface=back_surface or None,
                    observer=reader,
                    requirement_path=req_path,
                )
            )
    return diagnostics


_HAND_FIELD_KEYS = ("effector_side", "hand_side", "handedness", "effector_hand", "hand", "side_of_hand")


def _handedness_from_value(value):
    if isinstance(value, dict):
        for key in ("side", "hand_side", "effector_side", "hand", "value", "id", "name"):
            if key in value:
                result = _handedness_from_value(value.get(key))
                if result in ("left", "right", "both"):
                    return result
        return None
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    low = raw.lower()
    norm = re.sub(r"[\s\-]+", "_", low)
    if "左右" in raw or "双手" in raw or re.search(r"(?:^|_)(?:both|two|left_and_right|right_and_left)(?:_|$)", norm):
        return "both"
    has_left = bool(re.search(r"(?:^|_)left(?:_|$)", norm)) or "左手" in raw or "左" in raw
    has_right = bool(re.search(r"(?:^|_)right(?:_|$)", norm)) or "右手" in raw or "右" in raw
    if has_left and has_right:
        return "both"
    if has_left:
        return "left"
    if has_right:
        return "right"
    return None


def _action_handedness(action):
    values = []
    for key in _HAND_FIELD_KEYS:
        if key in action:
            result = _handedness_from_value(action.get(key))
            if result in ("left", "right"):
                values.append(result)
    if "effector" in action:
        result = _handedness_from_value(action.get("effector"))
        if result in ("left", "right"):
            values.append(result)
    return values


def _check_effector_binding_conflicts(shot, path):
    diagnostics = []
    actions = shot.get("visible_actions")
    if not isinstance(actions, list):
        return diagnostics
    groups = {}
    single_conflicts = set()
    for index, action in enumerate(actions):
        if not isinstance(action, dict):
            continue
        action_path = f"{path}.visible_actions[{index}]"
        values = _action_handedness(action)
        if not values:
            continue
        sides = set(values)
        actor = action.get("actor")
        actor_key = _ref_norm(actor)
        actor_label = _entity_label(actor) or "(未命名角色)"
        if len(sides) > 1:
            single_conflicts.add(index)
            diagnostics.append(
                _diag(
                    "EFFECTOR_BINDING_CONFLICT",
                    ERROR,
                    action_path,
                    (
                        f"同一动作对角色 {actor_label!r} 同时声明左手与右手绑定"
                        f"（{', '.join(sorted(sides))}）。请保留实际使用的一侧，"
                        "并让角色自身左右与当前机位投影互相印证，而不是互相代替。"
                    ),
                    actor=actor_label,
                )
            )
            continue
        if not actor_key:
            continue
        action_id = ""
        for key in ("action_id", "id", "relation_id", "action"):
            value = action.get(key)
            if isinstance(value, str) and value.strip():
                action_id = _ref_norm(value)
                break
        if not action_id:
            continue
        groups.setdefault((action_id, actor_key), []).append(
            {
                "side": next(iter(sides)),
                "path": action_path,
                "actor": actor_label,
                "action_id": action_id,
                "scope": _action_instant_scope(action),
            }
        )

    for (action_id, _actor_key), items in groups.items():
        conflict_pair = None
        for first_index, first in enumerate(items):
            for second in items[first_index + 1:]:
                if first["side"] == second["side"]:
                    continue
                if not _scopes_compatible(first["scope"], second["scope"]):
                    continue
                conflict_pair = (first, second)
                break
            if conflict_pair is not None:
                break
        if conflict_pair is None:
            continue
        target = conflict_pair[1]
        requested_paths = [item["path"] for item in items]
        if target["path"] in {d["path"] for d in diagnostics}:
            continue
        diagnostics.append(
            _diag(
                "EFFECTOR_BINDING_CONFLICT",
                ERROR,
                target["path"],
                (
                    f"同一动作 {action_id!r} 对同一角色 {target['actor']!r} 出现互斥的左右手绑定记录："
                    f"{' / '.join(requested_paths)}。同一瞬间的一只手不能同时归属左右两侧；"
                    "请统一角色自身左右，并按当前机位重算画面投影。"
                ),
                action_id=action_id,
                actor=target["actor"],
            )
        )
    return diagnostics


# ---------------------------------------------------------------------------
# Sequences


def _seq_text(value):
    return isinstance(value, str) and bool(value.strip())


def _seq_number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _seq_covered(data, edge, entity, attr, old, new):
    for field in ("state_transitions", "continuity_exceptions"):
        rows = data.get(field)
        if not isinstance(rows, list):
            continue
        for item in rows:
            if not isinstance(item, dict) or (item.get("from_shot"), item.get("to_shot")) != edge:
                continue
            target = item.get("entity")
            if isinstance(target, dict):
                target = target.get("id")
            if target != entity or item.get("attribute", "") != attr:
                continue
            if any(key in item and not _json_values_equal(item[key], value)
                   for key, value in (("before", old), ("after", new))):
                continue
            if field == "state_transitions":
                if _seq_text(item.get("cause")) or item.get("intentional_exception") is True:
                    return True
            elif _seq_text(item.get("reason")):
                return True
    return False


def _seq_changes(outgoing, incoming):
    if not isinstance(outgoing, dict) or not isinstance(incoming, dict):
        return
    for entity, old in outgoing.items():
        if not _seq_text(entity) or entity not in incoming:
            continue
        new = incoming[entity]
        if isinstance(old, dict) and isinstance(new, dict):
            for attr, value in old.items():
                if _seq_text(attr) and attr in new:
                    yield entity, attr, value, new[attr]
        elif not isinstance(old, (dict, list)) and not isinstance(new, (dict, list)):
            yield entity, "", old, new


def _seq_side(value):
    token = _normalize_token(value)
    if token in ("left", "screen_left", "左", "画左", "画面左"):
        return -1
    if token in ("right", "screen_right", "右", "画右", "画面右"):
        return 1
    return 0


def _seq_direction(a, b, path):
    x, y = a.get("screen_direction"), b.get("screen_direction")
    if not isinstance(x, dict) or not isinstance(y, dict):
        return
    if not _seq_text(x.get("axis_id")) or x["axis_id"] != y.get("axis_id"):
        return
    if y.get("intentional_exception") is True:
        return
    for key in ("axis_side", "screen_side"):
        if key == "screen_side" and (
            not _seq_text(x.get("entity")) or x["entity"] != y.get("entity")
        ):
            continue
        if _seq_side(x.get(key)) * _seq_side(y.get(key)) == -1:
            yield _diag("SEQUENCE_DIRECTION_FLIP", ERROR, f"{path}.screen_direction.{key}",
                        "同轴交界方向相反。核实调度或标明有意换侧。", axis_id=x["axis_id"])


def _seq_cut_reason(shot):
    if "cut_reason" in shot:
        value = shot.get("cut_reason")
    elif "cut_motivation" in shot:
        value = shot.get("cut_motivation")
    else:
        return False
    if isinstance(value, dict):
        return any(
            _seq_text(value.get(key))
            for key in ("why", "reason", "description", "motivation", "text", "说明", "理由")
        )
    return bool(_seq_text(value))


def _seq_edges(data, path):
    shots = data.get("shots")
    if not isinstance(shots, list):
        return
    ids = [s.get("id") for s in shots if isinstance(s, dict)]
    counts = Counter(k for k in ids if _seq_text(k))
    for i, (a, b) in enumerate(zip(shots, shots[1:]), 1):
        if not isinstance(a, dict) or not isinstance(b, dict):
            continue
        loc = f"{path}.shots[{i}]"
        cut_in = b.get("cut_in", _MISSING)
        requires_reason = (cut_in is True) or (
            data.get("edit_complete") is True and cut_in is not False
        )
        if requires_reason and not _seq_cut_reason(b):
            yield _diag("SEQUENCE_CUT_REASON_MISSING", ERROR, loc + ".cut_reason",
                        "请给本次切入一个可说明的动机。")
        edge = (a.get("id"), b.get("id"))
        if not all(_seq_text(k) and counts[k] == 1 for k in edge):
            continue
        if a.get("scene_id") != b.get("scene_id") or b.get("continuous") is False:
            continue
        for entity, attr, old, new in _seq_changes(a.get("state_out"), b.get("state_in")):
            if old is None or new is None or _json_values_equal(old, new):
                continue
            if _seq_covered(data, edge, entity, attr, old, new):
                continue
            keys = (entity, attr) if attr else (entity,)
            suffix = "".join("[" + json.dumps(k, ensure_ascii=False) + "]" for k in keys)
            yield _diag("SEQUENCE_STATE_JUMP", ERROR, loc + ".state_in" + suffix,
                        "相邻镜的同一状态不接，请核对变化原因或对应例外。",
                        from_shot=edge[0], to_shot=edge[1], entity=entity, attribute=attr)
        yield from _seq_direction(a, b, loc)


def _seq_intervals(row, loc, diagnostics):
    spans = []
    for start, end in (("in", "out"), ("start", "end")):
        for key in (start, end):
            if key in row and not (_seq_number(row[key]) or _seq_text(row[key])):
                diagnostics.append(_diag("SEQUENCE_TIME_INVALID", ERROR, loc + "." + key,
                                         "时间须为有限数字或非空事件标记。"))
        lo, hi = row.get(start), row.get(end)
        if _seq_number(lo) and _seq_number(hi):
            if hi < lo:
                diagnostics.append(_diag("SEQUENCE_TIME_REVERSED", ERROR, loc + "." + end,
                                         "同一事件的结束早于开始。"))
            else:
                spans.append((lo, hi))
    has_io = "in" in row or "out" in row
    has_se = "start" in row or "end" in row
    if has_io and has_se:
        diagnostics.append(
            _diag(
                "SEQUENCE_TIMELINE_TIME_CONFLICT",
                ERROR,
                loc,
                "同一事件同时提供 in/out 与 start/end 时间字段，请只保留一组。",
            )
        )
        if len(spans) == 2 and spans[0] == spans[1]:
            return spans[0]
        return None
    return spans[0] if len(spans) == 1 else None


def _seq_tracks(data, path):
    diagnostics = []
    overlaps = []
    events = {"audio_timeline": {}, "picture_timeline": {}}

    def invalid(loc):
        diagnostics.append(_diag("SEQUENCE_FIELD_TYPE", ERROR, loc, "请核对序列容器或事件类型。"))

    for field, index in events.items():
        track = data.get(field, [])
        loc = f"{path}.{field}"
        if isinstance(track, dict):
            for key in ("events", "tracks", "overlaps"):
                if key in track and not isinstance(track[key], list):
                    invalid(loc + "." + key)
            if isinstance(track.get("overlaps"), list):
                overlaps.extend((row, f"{loc}.overlaps[{i}]") for i, row in enumerate(track["overlaps"]))
            track = track.get("events", [])
            loc += ".events"
        if not isinstance(track, list):
            continue  # Top-level type handled by _check_sequence_structure.
        for i, row in enumerate(track):
            pos = f"{loc}[{i}]"
            if not isinstance(row, dict):
                invalid(pos)
                continue
            span = _seq_intervals(row, pos, diagnostics)
            key = row.get("id")
            if _seq_text(key):
                if key in index:
                    if data.get("edit_complete") is True:
                        diagnostics.append(
                            _diag(
                                "SEQUENCE_EVENT_ID_DUPLICATE",
                                ERROR,
                                pos + ".id",
                                "同一轨道内事件 id 必须唯一。",
                            )
                        )
                    index[key] = None
                else:
                    index[key] = (row, span)
    raw = data.get("audio_overlap", [])
    if isinstance(raw, dict):
        overlaps.append((raw, path + ".audio_overlap"))
    elif isinstance(raw, list):
        overlaps.extend((row, f"{path}.audio_overlap[{i}]") for i, row in enumerate(raw))
    else:
        invalid(path + ".audio_overlap")
    for row, loc in overlaps:
        if not isinstance(row, dict):
            continue  # Legacy overlap notes have no prescribed item shape.
        kind = _normalize_token(row.get("kind"))
        if kind not in ("j", "j_cut", "声先入", "l", "l_cut", "声后出"):
            continue
        refs = ("audio_id", "from_picture", "to_picture")
        if not all(_seq_text(row.get(k)) for k in refs):
            diagnostics.append(_diag("SEQUENCE_OVERLAP_INVALID", ERROR, loc,
                                     "明确的错剪需要声音事件及前后画面事件编号。"))
            continue
        sound, prev, nxt = [events[track].get(row[key]) for track, key in
                            zip(("audio_timeline", "picture_timeline", "picture_timeline"), refs)]
        if not all((sound, prev, nxt)):
            if data.get("edit_complete") is True:
                diagnostics.append(_diag("SEQUENCE_OVERLAP_INVALID", ERROR, loc,
                                         "已定剪辑的事件引用缺失或不唯一。"))
            continue
        lead = kind in ("j", "j_cut", "声先入")
        owner = (nxt if lead else prev)[0].get("shot_id")
        source = sound[0].get("shot_id")
        wrong = _seq_text(owner) and _seq_text(source) and source != owner
        if prev[1] and nxt[1] and nxt[1][1] <= prev[1][0]:
            wrong = True
        if prev[1] and nxt[1] and sound[1] and prev[1][1] == nxt[1][0]:
            wrong |= not (sound[1][0] < nxt[1][0] < sound[1][1])
        if wrong or row["from_picture"] == row["to_picture"]:
            diagnostics.append(_diag("SEQUENCE_OVERLAP_INVALID", ERROR, loc,
                                     "核对声源所属镜、前后画面及是否实际跨越硬切点。"))
    return diagnostics


# Optional clip-local or programme-wide video/audio declarations.
_AV_BANS = ("no_music", "no_dialogue", "full_silence")
_AV_SCORE = ("score", "non_diegetic_music")
_AV_SOUND = ("foley", "sfx", "sound_effect", "room_tone", "ambience", "ambient",
             "environment", "music", "diegetic_music", "breath", "reverb", "voiceover")
_AV_ROWS = ("beats", "events", "dialogue", "sound_cues", "audio_events",
            "full_silence_windows", "silence_windows", *_AV_SCORE)


def _av_flags(data, path, names, diagnostics):
    for name in names:
        if name in data and type(data[name]) is not bool:
            diagnostics.append(_diag("AV_FLAG_TYPE", ERROR, path + "." + name,
                                     "请使用布尔值 true 或 false。"))


def _av_before(a, b):
    # Absolute tolerance only, without converting arbitrary JSON integers to floats.
    if a >= b:
        return False
    if type(a) is int and type(b) is int:
        return True
    if type(a) is not type(b) and (abs(a) >= 2**53 or abs(b) >= 2**53):
        return True
    try:
        return b - a > 1e-9
    except OverflowError:
        return True


def _av_overlap(a, b):
    return _av_before(max(a[0], b[0]), min(a[1], b[1]))


def _av_same_time(a, b):
    return not _av_before(a, b) and not _av_before(b, a)


def _av_words(row):
    return next(
        (row[k].strip() for k in ("text", "line", "dialogue") if _seq_text(row.get(k))),
        None,
    )


def _av_duration(parts, diagnostics):
    values = []
    for data, path in parts:
        for key in ("duration_s", "duration"):
            value = data.get(key)
            if value is None or _seq_text(value):
                continue  # Unknown or editorial label, never parse prose as seconds.
            if not _seq_number(value) or value <= 0:
                diagnostics.append(_diag("AV_DURATION_INVALID", ERROR, path + "." + key,
                                         "数字时长须为有限正秒数。"))
            else:
                values.append((value, path + "." + key))
    if values:
        low, high = min(values), max(values)
        if _av_before(low[0], high[0]):
            diagnostics.append(_diag("AV_DURATION_CONFLICT", ERROR, high[1],
                                     "同一时基的时长声明不一致。", counterpart_path=low[1]))
            return None
        return high[0]


def _av_rows(data, path, diagnostics, *, sequence=False, beat=False):
    for field in _AV_ROWS + ("audio_timeline", "picture_timeline"):
        if beat and field not in ("events", "dialogue", "sound_cues"):
            continue
        value = data.get(field)
        if value is None:
            continue
        loc = path + "." + field
        track = field in ("audio_timeline", "picture_timeline")
        if track and isinstance(value, dict):
            value = value.get("events")
            loc += ".events"
            if value is None:
                continue
        is_list = isinstance(value, list)
        if is_list:
            items = ((v, f"{loc}[{i}]") for i, v in enumerate(value))
        elif not track and field != "beats":
            items = ((value, loc),)
        else:
            continue
        for row, pos in items:
            loose = field == "dialogue" and _seq_text(row)
            if loose:
                row = {"text": row}
            if field == "beats" and _seq_text(row):
                continue
            if not isinstance(row, dict):
                if is_list and not (track and sequence):
                    diagnostics.append(
                        _diag("SEQUENCE_FIELD_TYPE", ERROR, pos, "事件条目必须是对象。")
                    )
                continue
            yield field, row, pos, track and sequence, loose
            if field == "beats":
                yield from _av_rows(row, pos, diagnostics, beat=True)


def _av_span(row, pos, duration, legacy, diagnostics):
    # Sequence tracks already emitted Phase 2 diagnostics, including mixed fields.
    issues = []
    span = _seq_intervals(row, pos, issues)
    if not legacy:
        diagnostics.extend(issues)
    if issues:
        return None
    if span and span[0] == span[1]:
        if not legacy:
            diagnostics.append(_diag("AV_EMPTY_INTERVAL", ERROR, pos,
                                     "持续事件的结束必须晚于开始。"))
            return None
        span = None
    if duration is not None:
        for key in ("start", "end", "in", "out"):
            value = row.get(key)
            if _seq_number(value) and (_av_before(value, 0) or _av_before(duration, value)):
                diagnostics.append(_diag("AV_TIME_OUT_OF_RANGE", ERROR, pos + "." + key,
                                         "事件端点超出本段时间范围。"))
                return None
    return span


def _av_scope(parts, *, parent=None, sequence=False):
    """One time base. A shot entry and its embedded shot_spec share local time."""
    diagnostics = []
    duration = _av_duration(parts, diagnostics)
    sources = [data for data, _ in parts]
    if parent is not None:
        sources.append(parent)
    final = any(data.get("edit_complete") is True for data in sources)
    bans = {key for key in _AV_BANS if any(d.get(key) is True for d in sources)}
    windows, sounds, voices = [], [], {}
    for data, path in parts:
        flags = _AV_BANS if sequence else (*_AV_BANS, "edit_complete")
        _av_flags(data, path, flags, diagnostics)
        for field, row, pos, legacy, loose in _av_rows(data, path, diagnostics, sequence=sequence):
            span = _av_span(row, pos, duration, legacy, diagnostics)
            if field in ("picture_timeline", "beats"):
                continue
            kind = _normalize_token(row.get("kind", row.get("type")))
            if field in ("silence_windows", "full_silence_windows"):
                mode = "full_silence"
                if field == "silence_windows":
                    if "mode" in row:
                        mode = _normalize_token(row.get("mode"))
                    else:
                        for alias in ("scope", "kind", "type"):
                            cand = _normalize_token(row.get(alias))
                            if cand in _AV_BANS:
                                mode = cand
                                break
                if span and mode in _AV_BANS:
                    windows.append((mode, span, pos))
                continue
            dialogue = field == "dialogue" or kind == "dialogue"
            score = field in _AV_SCORE or kind in _AV_SCORE
            audio_container = field in ("sound_cues", "audio_events", "audio_timeline",
                                        "dialogue", *_AV_SCORE)
            if audio_container or dialogue or score or kind in _AV_SOUND or "audible" in row:
                _av_flags(row, pos, ("muted", "enabled", "audible"), diagnostics)
            if not (dialogue or score or kind in _AV_SOUND or "audible" in row):
                continue
            muted = (row.get("muted") is True or row.get("enabled") is False
                     or row.get("audible") is False)
            if dialogue:
                words = _av_words(row) is not None
                speaker = row.get("speaker")
                if isinstance(speaker, dict):
                    speaker = speaker.get("id")
                if not _seq_text(speaker):
                    if final or (words and not loose) or span:
                        diagnostics.append(_diag("DIALOGUE_SPEAKER_MISSING", ERROR,
                                                 pos + ".speaker", "请绑定台词的发声者。"))
                elif not muted and span:
                    voices.setdefault(speaker.strip(), []).append((span, pos, row))
                if muted or (not words and row.get("audible") is not True):
                    continue
            elif muted:
                continue
            elif not (score or kind in _AV_SOUND or row.get("audible") is True):
                continue
            elif not kind and row.get("audible") is not True and not span:
                continue
            category = "no_dialogue" if dialogue else "no_music" if score else None
            sounds.append((category, span, pos))

    codes = {"full_silence": "FULL_SILENCE_CONFLICT", "no_music": "NO_MUSIC_CONFLICT",
             "no_dialogue": "NO_DIALOGUE_CONFLICT"}
    for category, span, pos in sounds:
        for mode in ("full_silence", category):
            if mode is None:
                continue
            if mode in bans:
                diagnostics.append(_diag(codes[mode], ERROR, pos, "发声事件违反 " + mode))
            elif span:
                for policy, window, origin in windows:
                    if mode == policy and _av_overlap(span, window):
                        diagnostics.append(_diag(codes[mode], ERROR, pos,
                                                 "发声事件进入禁声区。", counterpart_path=origin))
                        break
    for lines in voices.values():
        active = []
        for span, pos, row in sorted(lines, key=lambda item: item[0]):
            active = [item for item in active if _av_before(span[0], item[0][1])]
            for previous, origin, other in active:
                if not _av_overlap(span, previous):
                    continue
                # A second view of one utterance is not another performance.
                row_words, other_words = _av_words(row), _av_words(other)
                if (_seq_text(row.get("utterance_id"))
                        and row["utterance_id"] == other.get("utterance_id")
                        and not (row_words is not None and other_words is not None
                                 and row_words != other_words)):
                    continue
                if (_seq_text(row.get("id")) and row["id"] == other.get("id")
                        and all(_av_same_time(a, b) for a, b in zip(previous, span))
                        and all(row.get(k) == other.get(k)
                                for k in ("text", "line", "dialogue"))):
                    continue
                diagnostics.append(_diag("DIALOGUE_SPEAKER_OVERLAP", ERROR, pos,
                                         "同一发声者的两句台词重叠。", counterpart_path=origin))
                break
            active.append((span, pos, row))
    return diagnostics


def _check_sequence_structure(data, path):
    diagnostics = []
    if "edit_complete" in data and type(data["edit_complete"]) is not bool:
        diagnostics.append(
            _diag(
                "SEQUENCE_FIELD_TYPE",
                ERROR,
                f"{path}.edit_complete",
                "edit_complete 必须是布尔值。",
            )
        )
    list_fields = ("beats", "shots", "state_transitions")
    for field in list_fields:
        if field in data and data[field] is not None and not isinstance(data[field], list):
            diagnostics.append(
                _diag(
                    "SEQUENCE_FIELD_TYPE",
                    ERROR,
                    f"{path}.{field}",
                    f"{field} 必须是数组。",
                )
            )
    for field in ("audio_timeline", "picture_timeline"):
        if field in data and data[field] is not None and not isinstance(data[field], (dict, list)):
            diagnostics.append(
                _diag(
                    "SEQUENCE_FIELD_TYPE",
                    ERROR,
                    f"{path}.{field}",
                    f"{field} 必须是事件数组或含 events 的对象。",
                )
            )
    shots = data.get("shots")
    if isinstance(shots, list):
        edit_complete = data.get("edit_complete") is True
        seen_ids = set()
        for index, shot in enumerate(shots):
            loc = f"{path}.shots[{index}]"
            if not isinstance(shot, dict):
                if edit_complete:
                    diagnostics.append(
                        _diag(
                            "SEQUENCE_SHOT_ID_INVALID",
                            ERROR,
                            loc + ".id",
                            "定剪序列的每个镜条目都必须提供非空字符串 id。",
                        )
                    )
                continue
            if "cut_in" in shot and type(shot["cut_in"]) is not bool:
                diagnostics.append(
                    _diag(
                        "SEQUENCE_FIELD_TYPE",
                        ERROR,
                        loc + ".cut_in",
                        "cut_in 必须是布尔值。",
                    )
                )
            if edit_complete:
                shot_id = shot.get("id")
                if not _seq_text(shot_id):
                    diagnostics.append(
                        _diag(
                            "SEQUENCE_SHOT_ID_INVALID",
                            ERROR,
                            loc + ".id",
                            "定剪序列的每个镜头 id 必须是非空字符串。",
                        )
                    )
                elif shot_id in seen_ids:
                    diagnostics.append(
                        _diag(
                            "SEQUENCE_SHOT_ID_DUPLICATE",
                            ERROR,
                            loc + ".id",
                            "定剪序列的镜头 id 必须唯一。",
                        )
                    )
                else:
                    seen_ids.add(shot_id)
            diagnostics.extend(_check_references(shot, loc, sequence=True))
            nested = shot.get("shot_spec")
            parts = [(shot, loc)]
            if isinstance(nested, dict):
                parts.append((nested, loc + ".shot_spec"))
            diagnostics.extend(_av_scope(parts, parent=data))
            if isinstance(nested, dict):
                diagnostics.extend(_check_shot_content(nested, loc + ".shot_spec", sequence=True))
    return diagnostics


# ---------------------------------------------------------------------------
# Content checkers


def _check_scene_content(scene, path, source=None):
    diagnostics = []
    if not isinstance(scene, dict):
        return [
            _diag(
                "INVALID_SPEC_TYPE",
                ERROR,
                path,
                "SceneSpec 必须是 JSON 对象。",
            )
        ]
    diagnostics.extend(_check_locks(scene, path))
    diagnostics.extend(_check_references(scene, path))
    diagnostics.extend(_check_required_text(scene, path))
    return diagnostics


def _check_shot_content(shot, path, *, sequence=False):
    diagnostics = []
    if not isinstance(shot, dict):
        return [
            _diag("INVALID_SPEC_TYPE", ERROR, path, "ShotSpec 必须是 JSON 对象。")
        ]
    diagnostics.extend(_check_actions(shot, path))
    diagnostics.extend(_check_action_support_conflicts(shot, path))
    diagnostics.extend(_check_frame_part_conflicts(shot, path))
    diagnostics.extend(_check_surface_reader_conflicts(shot, path))
    diagnostics.extend(_check_effector_binding_conflicts(shot, path))
    diagnostics.extend(_check_scale_visibility(shot, path))
    diagnostics.extend(_check_locks(shot, path))
    diagnostics.extend(_check_required_text(shot, path))
    diagnostics.extend(_check_references(shot, path, sequence=sequence, video=True))
    if not sequence:
        diagnostics.extend(_av_scope([(shot, path)]))
    return diagnostics


def _check_sequence_content(sequence, path):
    diagnostics = []
    if not isinstance(sequence, dict):
        return [
            _diag("INVALID_SPEC_TYPE", ERROR, path, "SequenceSpec 必须是 JSON 对象。")
        ]
    diagnostics.extend(_check_sequence_structure(sequence, path))
    diagnostics.extend(_check_locks(sequence, path))
    diagnostics.extend(_check_references(sequence, path, sequence=True))
    diagnostics.extend(_seq_edges(sequence, path))
    diagnostics.extend(_seq_tracks(sequence, path))
    diagnostics.extend(_av_scope([(sequence, path)], sequence=True))
    diagnostics.extend(_check_required_text(sequence, path))
    return diagnostics


def validate_scene(data, source=None):
    """Validate scene facts / locks / references and return a report dict."""
    return _report(_check_scene_content(data, "$", source), source=source, kind="scene")


def validate_shot(data, source=None):
    """Validate shot-level actions, scale conflicts, locks, text and references."""
    return _report(_check_shot_content(data, "$"), source=source, kind="shot")


def validate_sequence(data, source=None):
    """Validate sequence structure and shared locks / references / text."""
    return _report(_check_sequence_content(data, "$"), source=source, kind="sequence")


def validate_reference(reference, source=None):
    """Validate one reference binding or a list of reference bindings."""
    holder = {"references": reference if isinstance(reference, list) else [reference]}
    diagnostics = _check_references(holder, "$")
    return _report(diagnostics, source=source, kind="reference")


def validate_document(kind, data, source=None):
    """Validate by document kind: 'scene', 'shot', 'sequence' or 'reference'."""
    key = str(kind).strip().lower()
    if key == "scene":
        return validate_scene(data, source=source)
    if key == "shot":
        return validate_shot(data, source=source)
    if key == "sequence":
        return validate_sequence(data, source=source)
    if key == "reference":
        return validate_reference(data, source=source)
    raise ValueError(f"unknown document kind: {kind!r}")


def _load_json(path):
    with Path(path).open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def _escape_surrogates(text):
    if not any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return text
    return "".join(
        f"\\u{ord(ch):04x}" if 0xD800 <= ord(ch) <= 0xDFFF else ch
        for ch in text
    )


def _configure_stdout():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


def main(argv=None):
    _configure_stdout()
    parser = argparse.ArgumentParser(
        description=(
            "Lightweight standard-library validator for Framecraft vNext "
            "SceneSpec / ShotSpec / SequenceSpec / reference binding contracts."
        )
    )
    parser.add_argument("--scene", action="append", default=[], metavar="FILE", help="SceneSpec JSON file (repeatable)")
    parser.add_argument("--shot", action="append", default=[], metavar="FILE", help="ShotSpec JSON file (repeatable)")
    parser.add_argument("--sequence", action="append", default=[], metavar="FILE", help="SequenceSpec JSON file (repeatable)")
    parser.add_argument("--reference", action="append", default=[], metavar="FILE", help="Reference binding object or array JSON file (repeatable)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON report")
    args = parser.parse_args(argv)

    inputs = []
    for kind, paths in (("scene", args.scene), ("shot", args.shot), ("sequence", args.sequence), ("reference", args.reference)):
        for path in paths:
            inputs.append((kind, path))

    if not inputs:
        parser.error("at least one of --scene, --shot, --sequence or --reference is required")

    all_diagnostics = []
    file_reports = []
    for kind, path in inputs:
        try:
            data = _load_json(path)
        except OSError as exc:
            print(f"cannot read {path}: {exc}", file=sys.stderr)
            return 2
        except UnicodeDecodeError as exc:
            print(f"cannot decode {path} as UTF-8: {exc}", file=sys.stderr)
            return 2
        except json.JSONDecodeError as exc:
            print(f"invalid JSON in {path}: {exc}", file=sys.stderr)
            return 2
        report = validate_document(kind, data, source=str(path))
        all_diagnostics.extend(report["diagnostics"])
        file_reports.append(
            {
                "path": str(path),
                "kind": kind,
                "valid": report["valid"],
                "error_count": report["error_count"],
                "warning_count": report["warning_count"],
            }
        )

    errors = [item for item in all_diagnostics if item["severity"] == ERROR]
    warnings = [item for item in all_diagnostics if item["severity"] == WARNING]
    combined = {
        "valid": not errors,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "diagnostics": all_diagnostics,
        "files": file_reports,
    }

    if args.json:
        print(_escape_surrogates(json.dumps(combined, ensure_ascii=False, indent=2)))
    else:
        for item in all_diagnostics:
            label = "ERROR" if item["severity"] == ERROR else "WARNING"
            print(_escape_surrogates(f"{label} [{item['code']}] {item['path']}: {item['message']}"))
        if not all_diagnostics:
            print("OK: no errors or warnings")
        else:
            print(
                f"SUMMARY: {combined['error_count']} error(s), "
                f"{combined['warning_count']} warning(s)"
            )
    return 0 if combined["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
