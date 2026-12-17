"""Lightweight, standard-library-only checks for Framecraft Director Core vNext specs.

The optional enhanced runtime performs mechanical checks on SceneSpec, ShotSpec
and SequenceSpec without deciding aesthetics or adding style preferences.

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

CLI:
    python validate_spec.py --scene scene.json --shot shot.json --json
    python validate_spec.py --sequence sequence.json
Exit codes: 0 = no errors (warnings allowed), 1 = validation errors,
2 = usage / IO / JSON decoding error.
"""
from __future__ import annotations

import argparse
import json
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

TRANSFER_INTENT_WORDS = (
    "transfer",
    "deliver",
    "hand off",
    "handoff",
    "hand over",
    "pass to",
    "give to",
    "offer to",
    "pinch",
    "scoop",
    "ladle",
    "conceal",
    "hide",
    "stow",
    "夹",
    "递",
    "移交",
    "传给",
    "递给",
    "转移",
    "藏进",
    "放进",
    "放入",
    "盛给",
    "喂",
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
                    and override_value == lock_value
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


def _check_references(data, path):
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


def _action_transfer_reason(action):
    """Return a human-readable reason if the action is transfer-like, else None."""
    kind_key = None
    kind = ""
    for key in ("kind", "action_type", "type", "relation", "relation_kind"):
        value = action.get(key)
        if isinstance(value, str) and value.strip():
            kind_key = key
            kind = _normalize_token(value)
            break

    explicit_transfer = any(action.get(key) is True for key in TRANSFER_FLAG_KEYS)
    explicit_non_transfer = any(
        key in action and action.get(key) is False for key in TRANSFER_FLAG_KEYS
    )
    for key in ("intent", "goal", "purpose"):
        value = action.get(key)
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in TRANSFER_KINDS:
                explicit_transfer = True
                break
            if any(word in normalized for word in TRANSFER_INTENT_WORDS):
                explicit_transfer = True
                break

    has_destination = _present(action.get("destination"))
    has_source = _present(action.get("source"))
    has_instrument = _present(action.get("instrument"))

    if explicit_transfer:
        return "声明了转移/递送意图"
    if kind and kind in TRANSFER_KINDS:
        return f"动作类型 {kind} 属于转移/递送/夹取类"
    if has_destination or has_source:
        return "声明了来源 source 或落点 destination"
    if explicit_non_transfer:
        return None
    if kind and kind in NON_TRANSFER_KINDS:
        return None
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
        diagnostics.extend(_check_required_text(action, action_path))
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
# Sequences


def _check_sequence_structure(data, path):
    diagnostics = []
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
        for index, shot in enumerate(shots):
            if not isinstance(shot, dict):
                continue
            nested = shot.get("shot_spec")
            if isinstance(nested, dict):
                diagnostics.extend(_check_shot_content(nested, f"{path}.shots[{index}].shot_spec"))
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


def _check_shot_content(shot, path):
    diagnostics = []
    if not isinstance(shot, dict):
        return [
            _diag("INVALID_SPEC_TYPE", ERROR, path, "ShotSpec 必须是 JSON 对象。")
        ]
    diagnostics.extend(_check_actions(shot, path))
    diagnostics.extend(_check_scale_visibility(shot, path))
    diagnostics.extend(_check_locks(shot, path))
    diagnostics.extend(_check_required_text(shot, path))
    diagnostics.extend(_check_references(shot, path))
    return diagnostics


def _check_sequence_content(sequence, path):
    diagnostics = []
    if not isinstance(sequence, dict):
        return [
            _diag("INVALID_SPEC_TYPE", ERROR, path, "SequenceSpec 必须是 JSON 对象。")
        ]
    diagnostics.extend(_check_sequence_structure(sequence, path))
    diagnostics.extend(_check_locks(sequence, path))
    diagnostics.extend(_check_references(sequence, path))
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
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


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
            "SceneSpec / ShotSpec / SequenceSpec contracts."
        )
    )
    parser.add_argument("--scene", action="append", default=[], metavar="FILE", help="SceneSpec JSON file (repeatable)")
    parser.add_argument("--shot", action="append", default=[], metavar="FILE", help="ShotSpec JSON file (repeatable)")
    parser.add_argument("--sequence", action="append", default=[], metavar="FILE", help="SequenceSpec JSON file (repeatable)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON report")
    args = parser.parse_args(argv)

    inputs = []
    for kind, paths in (("scene", args.scene), ("shot", args.shot), ("sequence", args.sequence)):
        for path in paths:
            inputs.append((kind, path))

    if not inputs:
        parser.error("at least one of --scene, --shot or --sequence is required")

    all_diagnostics = []
    file_reports = []
    for kind, path in inputs:
        try:
            data = _load_json(path)
        except OSError as exc:
            print(f"cannot read {path}: {exc}", file=sys.stderr)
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
        print(json.dumps(combined, ensure_ascii=False, indent=2))
    else:
        for item in all_diagnostics:
            label = "ERROR" if item["severity"] == ERROR else "WARNING"
            print(f"{label} [{item['code']}] {item['path']}: {item['message']}")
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
