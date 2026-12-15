#!/usr/bin/env python3
"""Offline checks against a dated Midjourney parameter manifest.

Exit 0: the checked offline subset passes. Exit 1: blocked input/configuration.
Exit 2: review is required. A pass is NOT a Midjourney run or an account/URL check.
Prefer --file PATH or --stdin for arbitrary input. This program never executes
prompt text and makes no network requests. Python standard library only.
"""
from __future__ import annotations

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, localcontext
from ipaddress import IPv6Address
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import parse_qsl, unquote, urlsplit

DEFAULT_MANIFEST = Path(__file__).resolve().parents[1] / "references" / "parameter-manifest.json"
MAX_INPUT_BYTES = 262_144
MAX_MANIFEST_BYTES = 1_048_576
MAX_NUMBER_CHARS = 128
NAME = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
FLAG = re.compile(r"--([A-Za-z0-9][A-Za-z0-9-]*)\Z")
INTEGER = re.compile(r"-?[0-9]+\Z")
NUMBER = re.compile(r"-?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)\Z")
RATIO = re.compile(r"([0-9]+):([0-9]+)\Z")
HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z", re.IGNORECASE)
KINDS = {"flag", "number", "ratio", "choice", "text", "references", "optional_text"}
ROLES = {"inspiration", "style", "edit"}
PLATFORMS = {"web", "discord"}
RESOLUTIONS = {"draft", "sd", "hd"}
SPEEDS = {"fast", "relax", "turbo"}
PROFILE_KINDS = {"personalization", "moodboard", "mixed"}
WRAPPED_PLACEHOLDER = re.compile(
    r"<[^<>]*(?:url|code|image|reference|profile|insert|replace|your|prompt)[^<>]*>"
    r"|\[\s*(?:your|insert|replace|paste|image_url|reference_url|style_code|profile_id|prompt|subject)[^\]]*\]"
    r"|\{\{[^{}]+\}\}",
    re.IGNORECASE,
)
BARE_TEMPLATE = re.compile(
    r"\b(?:YOUR|INSERT|REPLACE|PASTE)_(?:[A-Z0-9]+_)*(?:URL|CODE|ID|HERE)\b",
    re.IGNORECASE,
)
ID_PLACEHOLDER = re.compile(
    r"(?:IMAGE_URL|REFERENCE_URL|STYLE_CODE|PROFILE_ID|URL_[0-9]+)\Z",
    re.IGNORECASE,
)
SCOPE_NOTE = (
    "Only local syntax and the manifest's documented subset are checked. No "
    "Midjourney execution, URL fetching, reference provenance, account/profile "
    "access, moderation, image quality, or live compatibility has been checked."
)


class ManifestError(ValueError):
    """Invalid local compatibility data."""


@dataclass(frozen=True)
class Token:
    raw: str
    value: str
    outside_quotes: str
    start: int
    end: int
    has_quotes: bool = False

    @property
    def parameter_candidate(self) -> bool:
        return not self.has_quotes and self.raw.startswith("--")


@dataclass
class Report:
    issues: list[dict[str, Any]] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def add(self, level, code, message, *, category="syntax", token=None, parameter=None):
        issue = {"level": level, "code": code, "category": category, "message": message}
        if token is not None:
            issue["span"] = [token.start, token.end]
        if parameter is not None:
            issue["parameter"] = parameter
        if issue not in self.issues:
            self.issues.append(issue)

    def result(self):
        # Keep one readable summary per message, but keep every issue/span for edits.
        errors = list(dict.fromkeys(i["message"] for i in self.issues if i["level"] == "error"))
        reviews = [i["message"] for i in self.issues if i["level"] == "review"]
        warnings = [i["message"] for i in self.issues if i["level"] == "warning"]
        status = "blocked" if errors else "review" if reviews else "pass"
        return {
            "status": status, "ok": status == "pass",
            "syntax_ok": not any(i["level"] == "error" and i["category"] != "compatibility" for i in self.issues),
            "verified_subset_ok": status == "pass", "scope": "offline",
            "runtime_verified": False, "scope_note": SCOPE_NOTE,
            "errors": errors, "reviews": reviews, "warnings": warnings,
            "issues": self.issues, **self.details,
        }


def tokenize(prompt: str, report: Report) -> list[Token]:
    """Preserve offsets and double-quoted spans without shell parsing.

    Only escaped quotes/backslashes receive lexical treatment. Their actual
    interface semantics remain a review item. Apostrophes are ordinary text.
    """
    tokens = []
    i = 0
    while i < len(prompt):
        if prompt[i].isspace():
            i += 1
            continue
        start = i
        quoted = has_quotes = escaped = False
        value, outside = [], []
        while i < len(prompt) and (quoted or not prompt[i].isspace()):
            char = prompt[i]
            if char == "\\" and i + 1 < len(prompt) and prompt[i + 1] in ('"', "\\"):
                escaped = True
                value.extend((char, prompt[i + 1]))
                if not quoted:
                    outside.extend((char, prompt[i + 1]))
                i += 2
                continue
            if char == '"':
                has_quotes = True
                quoted = not quoted
                i += 1
                continue
            value.append(char)
            if not quoted:
                outside.append(char)
            i += 1
        token = Token(prompt[start:i], "".join(value), "".join(outside), start, i, has_quotes)
        tokens.append(token)
        if quoted:
            report.add("error", "unbalanced_quotes", "Unclosed double quote.", token=token)
        if escaped:
            report.add("review", "quote_escape", "Backslash quote/escape syntax needs interface review; shell semantics are not assumed.", token=token)
    return tokens


def _normalized_host(host: str) -> str:
    """Normalize DNS/IDNA or IPv6 syntax without resolving any address."""
    host = unquote(host, errors="strict")
    if ":" in host:
        IPv6Address(host)
        return host.lower()
    host = host.encode("idna").decode("ascii").lower().removesuffix(".")
    if len(host) > 253 or not all(HOST_LABEL.fullmatch(label) for label in host.split(".")):
        raise ValueError("Invalid HTTP(S) hostname syntax.")
    return host


def is_url(value: str) -> bool:
    """Syntax only: not reachability, public accessibility, or image content."""
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 for c in value):
        return False
    if any(c in value for c in '<>"\\') or re.search(r"%(?![0-9A-Fa-f]{2})", value):
        return False
    try:
        parts = urlsplit(value)
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname or not parts.hostname.strip("."):
            return False
        parts.port  # Access validates malformed/out-of-range ports.
        _normalized_host(parts.hostname)
    except (ValueError, UnicodeError):
        return False
    return True


def _strings(value):
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _number(value):
    return type(value) in (int, float) and (not isinstance(value, float) or math.isfinite(value))


def _validate_ratio_limits(limits, parameters, where):
    if not isinstance(limits, dict):
        raise ManifestError(f"Invalid ratio limits for {where}.")
    if "max_ratio" in limits and (not _number(limits["max_ratio"]) or limits["max_ratio"] <= 0):
        raise ManifestError(f"Invalid maximum ratio for {where}.")
    conditional = limits.get("max_ratio_by_parameter", {})
    if not isinstance(conditional, dict) or any(
        key not in parameters or not _number(value) or value <= 0
        for key, value in conditional.items()
    ):
        raise ManifestError(f"Invalid conditional ratio limits for {where}.")


def validate_manifest(data):
    """Fail closed on malformed manifests, including alias collisions."""
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ManifestError("Manifest requires schema_version 1.")
    verification, routes, parameters = (data.get(k) for k in ("verification", "routes", "parameters"))
    if not isinstance(verification, dict) or verification.get("status") not in ("verified", "unverified"):
        raise ManifestError("Manifest needs an explicit verification status.")
    if not isinstance(data.get("target_model"), str):
        raise ManifestError("Manifest needs target_model.")
    try:
        date.fromisoformat(verification["checked_at"])
    except (KeyError, TypeError, ValueError):
        raise ManifestError("Manifest needs an ISO checked_at date.") from None
    sources = verification.get("sources", [])
    if not _strings(sources) or any(not is_url(s) for s in sources) or (verification["status"] == "verified" and not sources):
        raise ManifestError("A verified manifest needs HTTP(S) source URLs.")
    if not isinstance(routes, dict) or not routes or not isinstance(parameters, dict):
        raise ManifestError("Manifest needs routes and parameters objects.")
    for name, route in routes.items():
        if not isinstance(name, str) or not isinstance(route, dict) or type(route.get("verified")) is not bool:
            raise ManifestError("Each route needs a name and verified boolean.")
        for key in ("max_prompt_chars", "allow_image_only_min", "max_reference_count"):
            if key in route and (type(route[key]) is not int or route[key] < (0 if key == "max_reference_count" else 1)):
                raise ManifestError(f"Invalid route {name}.{key}.")
        for key in ("requires_text", "requires_explicit_version", "allow_text_weights"):
            if key in route and type(route[key]) is not bool:
                raise ManifestError(f"Invalid route {name}.{key}.")
        if route.get("length_scope", "body") not in ("body", "whole"):
            raise ManifestError(f"Invalid route {name}.length_scope.")
        if "requires_reference" in route and route["requires_reference"] not in ROLES:
            raise ManifestError(f"Invalid route {name}.requires_reference.")
        if "expected_version" in route and not isinstance(route["expected_version"], str):
            raise ManifestError(f"Invalid route {name}.expected_version.")
        excluded_roles = route.get("disallowed_reference_roles", [])
        if not _strings(excluded_roles) or not set(excluded_roles).issubset(ROLES):
            raise ManifestError(f"Invalid route {name}.disallowed_reference_roles.")
    spellings = set()
    for name, spec in parameters.items():
        if not isinstance(name, str) or not NAME.fullmatch(name) or not isinstance(spec, dict):
            raise ManifestError("Invalid canonical parameter name/record.")
        if spec.get("kind") not in KINDS or type(spec.get("verified")) is not bool:
            raise ManifestError(f"Invalid parameter {name}.kind/verified.")
        for key in ("routes", "platforms", "aliases"):
            if not _strings(spec.get(key)):
                raise ManifestError(f"Parameter {name}.{key} must be a string list.")
        if not set(spec["routes"]).issubset(routes) or not set(spec["platforms"]).issubset(PLATFORMS):
            raise ManifestError(f"Parameter {name} names an undefined route/platform.")
        for alias in [name, *spec["aliases"]]:
            if not NAME.fullmatch(alias) or alias in spellings:
                raise ManifestError(f"Duplicate or invalid parameter alias: {alias}.")
            spellings.add(alias)
        for key in ("unsupported_routes", "conflicts", "requires", "weight_targets", "weight_platforms", "choices", "sources"):
            if key in spec and not _strings(spec[key]):
                raise ManifestError(f"Parameter {name}.{key} must be a string list.")
        if not set(spec.get("unsupported_routes", [])).issubset(routes):
            raise ManifestError(f"Parameter {name} names an undefined unsupported route.")
        if set(spec["routes"]) & set(spec.get("unsupported_routes", [])):
            raise ManifestError(f"Parameter {name} has contradictory route declarations.")
        if not set(spec.get("weight_platforms", [])).issubset(PLATFORMS):
            raise ManifestError(f"Invalid weight platforms for {name}.")
        for key in ("integer", "allow_codes", "allow_random", "allow_weights", "requires_text", "incompatible_with_moodboards"):
            if key in spec and type(spec[key]) is not bool:
                raise ManifestError(f"Invalid parameter {name}.{key}.")
        for key in ("min", "max", "max_ratio", "min_weight", "min_weight_exclusive", "max_weight"):
            if key in spec and not _number(spec[key]):
                raise ManifestError(f"Invalid numeric bound {name}.{key}.")
        for key in ("min_values", "max_values"):
            if key in spec and (type(spec[key]) is not int or spec[key] < 0):
                raise ManifestError(f"Invalid arity {name}.{key}.")
        if spec.get("min", -math.inf) > spec.get("max", math.inf) or spec.get("min_values", 0) > spec.get("max_values", math.inf):
            raise ManifestError(f"Reversed bounds for parameter {name}.")
        if spec["kind"] == "choice" and "choices" not in spec:
            raise ManifestError(f"Choice parameter {name} needs choices.")
        if spec["kind"] == "references" and spec.get("reference_role") not in ROLES:
            raise ManifestError(f"Reference parameter {name} needs a valid reference_role.")
        if "requires_reference" in spec and spec["requires_reference"] not in ROLES:
            raise ManifestError(f"Invalid reference dependency for {name}.")
        if "note" in spec and not isinstance(spec["note"], str):
            raise ManifestError(f"Invalid note for {name}.")
        if "value_role" in spec and spec["value_role"] != "profile_or_moodboard":
            raise ManifestError(f"Unknown identifier value_role for {name}.")
        if spec["kind"] in {"number", "ratio"} and (spec.get("min_values", 1) != 1 or spec.get("max_values", 1) != 1):
            raise ManifestError(f"Parameter {name} must take exactly one value.")
        _validate_ratio_limits(spec, parameters, name)
        if "ratio_limits_by_route" in spec:
            route_limits = spec["ratio_limits_by_route"]
            if not isinstance(route_limits, dict) or any(r not in routes for r in route_limits):
                raise ManifestError(f"Invalid route-specific ratio limits for {name}.")
            for route_name, limits in route_limits.items():
                _validate_ratio_limits(limits, parameters, f"{name}/{route_name}")
        if any(k not in parameters for k in [*spec.get("conflicts", []), *spec.get("requires", [])]):
            raise ManifestError(f"Parameter {name} has an unknown dependency/conflict.")
    return data


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ManifestError(f"Duplicate JSON manifest key: {key}.")
        result[key] = value
    return result


def _read_utf8(path: Path, limit: int) -> str:
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f"Input exceeds the offline reader limit of {limit} bytes.")
    return raw.decode("utf-8-sig")


def load_manifest(source=None):
    if isinstance(source, Mapping):
        return validate_manifest(dict(source))
    path = DEFAULT_MANIFEST if source is None else Path(source)
    return validate_manifest(json.loads(_read_utf8(path, MAX_MANIFEST_BYTES), object_pairs_hook=_unique_keys))


def _url_placeholder(value):
    """Check explicit templates in URL values, without guessing from filenames."""
    if WRAPPED_PLACEHOLDER.search(unquote(value)):
        return True
    parts = urlsplit(value)
    # profile_id is a legitimate query key or filename. YOUR_PROFILE_ID in a
    # query value/fragment remains a visible unresolved template.
    values = [item for _, item in parse_qsl(parts.query, keep_blank_values=True)]
    values.append(unquote(parts.fragment))
    return any(BARE_TEMPLATE.search(item) for item in values)


def _explicit_placeholder(value):
    if is_url(value):
        return bool(_url_placeholder(value))
    return bool(WRAPPED_PLACEHOLDER.search(value) or BARE_TEMPLATE.search(value))


def _identifier_placeholder(value):
    """Bare field names are placeholders only as complete identifier values."""
    return _explicit_placeholder(value) or bool(ID_PLACEHOLDER.fullmatch(value.strip()))


def _check_url(value, token, report, role):
    if not is_url(value):
        report.add("error", "invalid_reference_url", f"{role.capitalize()} reference requires a complete, well-formed HTTP(S) URL.", category="reference", token=token)
        return False
    parts = urlsplit(value)
    host = _normalized_host(parts.hostname)
    example = any(host == d or host.endswith("." + d) for d in ("example.com", "example.org", "example.net"))
    example = example or host.endswith((".example", ".invalid", ".test")) or host in {"example", "invalid", "test"}
    if example or _url_placeholder(value):
        report.add("error", "placeholder_reference", f"{role.capitalize()} reference is an example/placeholder URL; supply the actual reference.", category="reference", token=token)
        return False
    if parts.username is not None or parts.password is not None:
        report.add("review", "reference_credentials", "Credential-bearing reference URL needs an access check; no URL is fetched offline.", category="reference", token=token)
    if value.endswith((",", ";", ".")):
        report.add("warning", "url_trailing_punctuation", "Reference URL ends in punctuation; confirm it belongs to the actual link.", category="reference", token=token)
    return True


def _numeric_value(token, integer, report, key, trusted):
    if len(token.raw) > MAX_NUMBER_CHARS:
        report.add("error", "numeric_reader_limit", f"--{key} exceeds the checker's numeric literal limit ({MAX_NUMBER_CHARS} characters).", token=token, parameter=key)
        return None
    if token.has_quotes or not (INTEGER if integer else NUMBER).fullmatch(token.raw):
        report.add("error" if trusted else "review", "invalid_number", f"--{key} needs an unquoted {'integer' if integer else 'decimal number'}; commas, exponents, NaN and Infinity are outside the checked syntax.", token=token, parameter=key)
        return None
    return Decimal(token.raw)


def _reference_value(token, spec, report, key, trusted, platform):
    if token.has_quotes:
        report.add("review", "quoted_reference", "Quoted reference syntax is outside the verified subset; confirm the interface accepts it.", category="reference", token=token, parameter=key)
    value = token.value if token.has_quotes else token.raw
    if _identifier_placeholder(value):
        report.add("error", "placeholder_reference", f"--{key} contains an unresolved reference placeholder.", category="reference", token=token, parameter=key)
        return False
    base, weight = value, None
    # A numeric suffix can be weight syntax. A complete URL's other :: content
    # can belong to its path/query, so preserve it and ask for review instead
    # of inventing an invalid weight. IPv6 hostname colons are left intact.
    if "::" in value:
        candidate, weight_text = value.rsplit("::", 1)
        if is_url(candidate) or not is_url(value):
            numeric = len(weight_text) <= MAX_NUMBER_CHARS and NUMBER.fullmatch(weight_text)
            if numeric:
                base, weight = candidate, Decimal(weight_text)
            elif is_url(value):
                report.add("review", "ambiguous_reference_weight", "The complete URL contains :: content that may belong to its path/query or be an intended weight; the original URL is preserved for interface review.", category="reference", token=token, parameter=key)
            else:
                report.add("error", "invalid_reference_weight", "Reference weight must be a finite decimal literal after ::.", category="reference", token=token, parameter=key)
                return False
    if is_url(base):
        kind = "url"
        valid = _check_url(base, token, report, spec["reference_role"])
    elif re.fullmatch(r"[0-9]+", base) and spec.get("allow_codes"):
        kind, valid = "code", True
    elif base == "random" and spec.get("allow_random"):
        kind, valid = "random", True
        report.add("warning", "random_style", "Random style selection changes a comparison variable; record the resulting style before comparing iterations.", category="advice", token=token, parameter=key)
    else:
        report.add("error" if trusted else "review", "invalid_reference", f"--{key} value is not a reference type allowed by this manifest.", category="reference", token=token, parameter=key)
        return False
    if weight is not None:
        if not spec.get("allow_weights") or kind not in spec.get("weight_targets", []):
            report.add("review", "unverified_reference_weight", f"--{key} weighting for {kind} references is outside the verified subset.", category="compatibility", token=token, parameter=key)
        if platform not in spec.get("weight_platforms", []):
            report.add("review", "reference_weight_platform_unverified", f"--{key} URL/code weighting is not verified for {platform}; confirm the active interface syntax.", category="compatibility", token=token, parameter=key)
        # These bounds describe verified examples, not proven service rejections.
        outside = (
            ("min_weight" in spec and weight < Decimal(str(spec["min_weight"])))
            or ("min_weight_exclusive" in spec and weight <= Decimal(str(spec["min_weight_exclusive"])))
            or ("max_weight" in spec and weight > Decimal(str(spec["max_weight"])))
        )
        if outside:
            report.add("review", "weight_outside_verified_examples", "Reference weight is outside verified examples; actual service bounds need review.", category="compatibility", token=token, parameter=key)
    return valid


def _setting_state(name, selected, choices, params, report):
    """Record asserted Web state and explicit flags without guessing precedence."""
    explicit = [key for key in params if key in choices]
    ui_conflict = selected is not None and bool(explicit) and explicit != [selected]
    conflict = len(explicit) > 1 or ui_conflict
    if ui_conflict:
        report.add("review", "selected_setting_conflict", f"Selected Web {name} {selected!r} differs from prompt setting(s) {', '.join(explicit)}; confirm the intended setting without assuming an override.", category="compatibility")
    effective = None if conflict else explicit[0] if explicit else selected
    return {"selected": selected, "prompt": explicit, "effective": effective, "conflict": conflict}


def _check_selected_settings(settings, registry, mode, platform, snapshot_verified, report):
    for name, state in settings.items():
        # Matching explicit flags are already validated as parameters. A conflict
        # leaves precedence unresolved and must not silently select either side.
        if state["selected"] is None or state["conflict"] or state["prompt"]:
            continue
        key = state["effective"]
        spec = registry.get(key)
        if not spec or not spec["verified"]:
            report.add("review", "selected_setting_unverified", f"The selected {name} {key!r} needs compatibility review.", category="compatibility")
        if not spec:
            continue
        trusted = snapshot_verified and spec["verified"]
        if mode not in spec["routes"]:
            excluded = not spec["routes"] or mode in spec.get("unsupported_routes", [])
            level = "error" if trusted and excluded else "review"
            report.add(level, "selected_setting_route", f"The selected {name} {key!r} is {'excluded by this profile' if excluded else 'not verified'} for route {mode}.", category="compatibility")
        if platform not in spec["platforms"]:
            report.add("error" if trusted else "review", "selected_setting_platform", f"The selected {name} {key!r} is not documented for {platform} in this manifest.", category="compatibility")


def _check_ratio_bounds(values, spec, key, mode, params, resolution, trusted, report):
    if len(values) != 1:
        return
    value = values[0]
    ratio = RATIO.fullmatch(value.raw)
    if not ratio or any(len(part) > MAX_NUMBER_CHARS for part in ratio.groups()):
        return
    width, height = map(int, ratio.groups())
    if not width or not height:
        return  # The separate syntax check reports zero components.
    if "ratio_limits_by_route" in spec:
        limits = spec["ratio_limits_by_route"].get(mode, {})
    else:
        limits = spec  # Backward compatibility for explicit legacy manifests.
    conditional = limits.get("max_ratio_by_parameter", {})
    if "max_ratio" not in limits and not conditional:
        report.add("review", "ratio_range_unverified", f"Aspect-ratio syntax is checked, but bounds for route {mode} are not verified.", category="compatibility", token=value, parameter=key)
        return
    bounds = [Decimal(str(limits["max_ratio"]))] if "max_ratio" in limits else []
    unresolved = []
    for setting, bound in conditional.items():
        bound = Decimal(str(bound))
        if setting in RESOLUTIONS:
            if resolution["effective"] == setting:
                bounds.append(bound)
            elif resolution["effective"] is None:
                unresolved.append(bound)
        elif setting in params:
            bounds.append(bound)
    with localcontext() as context:
        context.prec = MAX_NUMBER_CHARS * 2 + 32
        exceeds = lambda bound: Decimal(max(width, height)) > bound * Decimal(min(width, height))
        if bounds and exceeds(min(bounds)):
            report.add("error" if trusted else "review", "ratio_out_of_range", f"Aspect ratio exceeds {min(bounds)}:1 for the known route/settings.", category="compatibility", token=value, parameter=key)
        elif any(exceeds(bound) for bound in unresolved):
            report.add("review", "resolution_required_for_ratio", "This aspect ratio depends on the resolution setting; confirm the resolution rather than assuming a default.", category="compatibility", token=value, parameter=key)
        elif not bounds:
            report.add("review", "ratio_range_unverified", f"No verified aspect-ratio bound applies to the known settings for route {mode}.", category="compatibility", token=value, parameter=key)


def _review_unexpanded_permutations(tokens, first, aliases, registry, report):
    # Do not decode URLs here: encoded braces remain URL content. Raw URL
    # braces may participate in expansion and are not silently declared safe.
    unquoted = " ".join(token.outside_quotes for token in tokens)
    if not re.search(r"\{[^{}]*,[^{}]*\}", unquoted):
        return False
    report.add("review", "permutation_syntax", "Unexpanded permutation or raw URL brace syntax needs interface review. Expand into individual prompts before checking parameter values, route/dependency compatibility and intended job count; those checks have not run for this batch.", category="compatibility")
    report.details["parameter_validation"] = "not_checked_for_unexpanded_permutations"
    spec, key = None, None
    for index, token in enumerate(tokens):
        if token.parameter_candidate:
            match = FLAG.fullmatch(token.raw)
            key = aliases.get(match[1].lower(), match[1].lower()) if match else None
            spec = registry.get(key)
            continue
        if index < first:
            if not token.has_quotes and token.raw.lower().startswith(("http:", "https:")):
                _check_url(token.raw, token, report, "inspiration")
            continue  # Body literal text retains its normal quotation behavior.
        identifier = spec and (spec["kind"] == "references" or spec.get("value_role") == "profile_or_moodboard")
        placeholder = _identifier_placeholder(token.value) if identifier else _explicit_placeholder(token.value)
        if placeholder:
            report.add("error", "unresolved_placeholder", "An unexpanded batch still contains an explicit unresolved template, including when quoted as a parameter value.", category="input", token=token, parameter=key)
        if spec and spec["kind"] == "references" and token.value.lower().startswith(("http:", "https:")):
            _check_url(token.value, token, report, spec["reference_role"])
    # Lexical/input errors are still reported, but the full prompt syntax was
    # not validated. Never imply a completed syntax pass for an unexpanded job.
    report.details["syntax_ok"] = False if any(i["level"] == "error" for i in report.issues) else None
    return True


def lint(prompt: str, mode="v9", inspiration=False, style_reference=False, ui=False, *,
         platform=None, inspiration_count=0, style_count=0, edit_count=0,
         selected_version=None, manifest=None, selected_resolution=None,
         selected_speed=None, p_kind=None, moodboard_count=0):
    """Counts/version are caller assertions about actual Web UI state.

    Legacy boolean reference options mean one Web attachment. They never prove
    a Discord reference or substitute one reference role for another.
    """
    report = Report()
    platform_declared = platform is not None or ui
    platform = platform if platform is not None else "web" if ui else "discord"
    report.details.update({"mode": mode, "platform": platform})
    if not isinstance(prompt, str):
        report.add("error", "invalid_input_type", "Prompt must be a Unicode string.", category="input")
        return report.result()
    try:
        size = len(prompt.encode("utf-8"))
    except UnicodeEncodeError:
        report.add("error", "invalid_unicode", "Prompt contains an invalid Unicode surrogate.", category="input")
        return report.result()
    if size > MAX_INPUT_BYTES:
        report.add("error", "input_reader_limit", f"Prompt exceeds the {MAX_INPUT_BYTES}-byte offline reader limit.", category="input")
        return report.result()
    if not isinstance(platform, str) or platform not in PLATFORMS or (ui and platform != "web"):
        report.add("error", "invalid_platform", "Choose one consistent platform: web or discord; --ui means web.", category="configuration")
        return report.result()
    counts = {"inspiration": inspiration_count, "style": style_count, "edit": edit_count, "moodboard": moodboard_count}
    if any(type(n) is not int or n < 0 for n in counts.values()) or any(type(v) is not bool for v in (ui, inspiration, style_reference)):
        report.add("error", "invalid_attachment_count", "Counts must be nonnegative integers; legacy switches must be booleans.", category="configuration")
        return report.result()
    if not isinstance(mode, str) or not mode or (selected_version is not None and (not isinstance(selected_version, str) or not selected_version)):
        report.add("error", "invalid_route_selection", "Mode and selected version must be nonempty strings.", category="configuration")
        return report.result()
    for name, value, choices in (("selected_resolution", selected_resolution, RESOLUTIONS),
                                 ("selected_speed", selected_speed, SPEEDS),
                                 ("p_kind", p_kind, PROFILE_KINDS)):
        if value is not None and (not isinstance(value, str) or value not in choices):
            report.add("error", "invalid_setting_value", f"{name} must be one of {', '.join(sorted(choices))}, or None when unknown.", category="configuration")
            return report.result()
    counts["inspiration"] = max(inspiration_count, int(inspiration))
    counts["style"] = max(style_count, int(style_reference))
    if platform == "discord" and (any(counts.values()) or any(v is not None for v in (selected_version, selected_resolution, selected_speed))):
        report.add("error", "web_state_in_discord", "Web attachment/selected-setting assertions cannot satisfy a Discord prompt; choose --platform web or use actual Discord syntax.", category="configuration")
    try:
        data = load_manifest(manifest)
    except FileNotFoundError:
        if manifest is not None:
            report.add("error", "manifest_missing", "The selected manifest does not exist.", category="configuration")
            return report.result()
        data = None
        report.add("review", "manifest_missing", "No bundled manifest is available; compatibility cannot be established.", category="compatibility")
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError) as exc:
        report.add("error", "manifest_invalid", f"Manifest could not be read/validated: {exc}", category="configuration")
        return report.result()
    registry = data["parameters"] if data else {}
    route = data["routes"].get(mode, {}) if data else {}
    snapshot_verified = bool(data and data["verification"]["status"] == "verified")
    route_verified = snapshot_verified and bool(route.get("verified"))
    report.details["compatibility_snapshot"] = {
        "target_model": data["target_model"] if data else None,
        "checked_at": data["verification"]["checked_at"] if data else None,
        "verified": snapshot_verified, "route_verified": route_verified,
    }
    if data and not snapshot_verified:
        report.add("review", "manifest_unverified", "The compatibility manifest is explicitly unverified.", category="compatibility")
    if data and not route:
        report.add("review", "route_unknown", f"Route {mode!r} is absent from the manifest.", category="compatibility")
    elif route and not route.get("verified"):
        report.add("review", "route_unverified", f"Route {mode!r} needs documentation review.", category="compatibility")
    aliases = {a: k for k, spec in registry.items() for a in [k, *spec["aliases"]]}
    if any((ord(c) < 32 and c not in "\t\n\r") or ord(c) == 127 for c in prompt):
        report.add("error", "control_character", "Prompt contains a control character that cannot be safely pasted.", category="input")
    if any(c in prompt for c in "\u200b\ufeff\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"):
        report.add("review", "invisible_format_character", "Invisible formatting/bidirectional controls require review before copying.", category="input")
    fence = chr(96) * 3
    if prompt.strip().startswith(fence) or prompt.strip().endswith(fence):
        report.add("error", "markdown_fence", "Supply prompt content without Markdown code fences.", category="input")
    if "\n" in prompt or "\r" in prompt:
        report.add("warning", "multiline_prompt", "Confirm how the selected interface pastes line breaks.", category="advice")
    tokens = tokenize(prompt, report)
    first = next((i for i, t in enumerate(tokens) if t.parameter_candidate), len(tokens))
    body = tokens[:first]
    unquoted_text = " ".join(token.outside_quotes for token in body
                             if not token.raw.lower().startswith(("http:", "https:")))
    if WRAPPED_PLACEHOLDER.search(unquoted_text) or BARE_TEMPLATE.search(unquoted_text):
        report.add("error", "unresolved_placeholder", "Replace unresolved placeholders before submitting.", category="input")
    body_end = tokens[first].start if first < len(tokens) else len(prompt)
    body_length, whole_length = len(prompt[:body_end].rstrip()), len(prompt)
    scope, limit = route.get("length_scope", "body"), route.get("max_prompt_chars")
    report.details["length"] = {"body_characters": body_length, "whole_characters": whole_length,
                               "units": "Unicode code points", "limit": limit, "limit_scope": scope}
    if limit is not None:
        if (whole_length if scope == "whole" else body_length) > limit:
            report.add("review", "prompt_too_long", f"{scope.capitalize()} length exceeds the documented {limit}-character threshold; the service may shorten/rewrite it. Review the final submitted text.", category="compatibility")
        elif scope == "body" and whole_length > limit:
            report.add("review", "whole_prompt_length_uncertain", "Whole prompt exceeds the limit although its body does not; suffix/attachment counting needs interface confirmation.", category="compatibility")
    if _review_unexpanded_permutations(tokens, first, aliases, registry, report):
        return report.result()
    for token in tokens:
        outside = token.outside_quotes
        if not token.parameter_candidate and not is_url(token.raw) and re.search(r"--[A-Za-z0-9]", outside):
            report.add("error", "unseparated_parameter", "Parameter-like text is not separated/quoted correctly; flags need two ASCII hyphens and a separate token.", token=token)
        dash = re.fullmatch(r"[\u2013\u2014\uff0d\u2212-]+([A-Za-z0-9][A-Za-z0-9-]*)", outside)
        if dash and not outside.startswith("--") and dash.group(1).lower() in aliases:
            report.add("error", "incorrect_parameter_dash", "Use two ASCII hyphens for parameter flags.", token=token)
        elif dash and any(c in outside for c in "\u2013\u2014\uff0d\u2212"):
            report.add("review", "possible_nonascii_parameter", "Possible parameter with a non-ASCII dash; confirm whether it is intended as prose or a flag.", token=token)
    references = {r: counts[r] if platform == "web" else 0 for r in ROLES}
    leading, text_tokens = True, []
    for token in body:
        if not token.has_quotes and token.raw.lower().startswith(("http:", "https:")):
            valid = _check_url(token.raw, token, report, "inspiration")
            if leading and platform == "discord":
                references["inspiration"] += int(valid)
            else:
                report.add("review", "unassigned_body_url", "A URL after descriptive text, or typed into Web prompt text, has no verified attachment role here; confirm its placement.", category="reference", token=token)
            continue
        leading = False
        if token.value.strip():
            text_tokens.append(token)
        if "::" in token.outside_quotes:
            level = "error" if route.get("allow_text_weights") is False and route_verified else "review"
            report.add(level, "text_weight_syntax", "Text :: syntax is outside the supported route; rewrite it as descriptive text. Style Reference URL weights are separate.", category="compatibility", token=token)
    params, param_tokens, records = {}, {}, []
    i = first
    while i < len(tokens):
        token, j = tokens[i], i + 1
        while j < len(tokens) and not tokens[j].parameter_candidate:
            j += 1
        values, i = tokens[i + 1:j], j
        match = FLAG.fullmatch(token.raw)
        if not match:
            report.add("error", "malformed_parameter", "Malformed parameter token: use --name and separate values without =, extra dashes or punctuation.", token=token)
            continue
        spelling = match.group(1)
        key = aliases.get(spelling.lower(), spelling.lower())
        if spelling != spelling.lower():
            report.add("review", "parameter_case", f"Use documented lowercase --{spelling.lower()}; case-insensitive acceptance is not assumed.", token=token, parameter=key)
        if key in params:
            report.add("error", "duplicate_parameter", f"Duplicate parameter/alias --{key}; keep one occurrence.", token=token, parameter=key)
        params.setdefault(key, values)
        param_tokens.setdefault(key, token)
        records.append((key, spelling, token, values))
    settings = {
        "resolution": _setting_state("resolution", selected_resolution, RESOLUTIONS, params, report),
        "speed": _setting_state("speed", selected_speed, SPEEDS, params, report),
    }
    report.details["settings"] = settings
    conflicted_parameters = {
        key for state in settings.values() if state["selected"] is not None and state["conflict"]
        for key in state["prompt"]
    }
    _check_selected_settings(settings, registry, mode, platform, snapshot_verified, report)
    if p_kind is not None and not params.get("p"):
        report.add("error", "profile_kind_without_values", "--p-kind describes actual explicit --p values; a missing or bare --p does not supply such values.", category="configuration")
    known_moodboard = bool(moodboard_count or (params.get("p") and p_kind in {"moodboard", "mixed"}))
    for key, spelling, token, values in records:
        spec = registry.get(key)
        if not spec or (spec["kind"] != "references" and spec.get("value_role") != "profile_or_moodboard"):
            for value in values:
                if _explicit_placeholder(value.value):
                    report.add("error", "unresolved_placeholder", f"--{key} contains an explicit unresolved template, including when quoted.", category="input", token=value, parameter=key)
        if not spec:
            report.add("review", "unknown_parameter", f"--{spelling} is not in the verified manifest; check official route/platform documentation.", category="compatibility", token=token, parameter=key)
            continue
        trusted = snapshot_verified and spec["verified"]
        severity = "error" if trusted else "review"
        if not spec["verified"]:
            report.add("review", "parameter_unverified", f"--{key} needs review. {spec.get('note', 'Compatibility is not fully established.')}", category="compatibility", token=token, parameter=key)
        if mode not in spec["routes"]:
            excluded = not spec["routes"] or mode in spec.get("unsupported_routes", [])
            level = severity if excluded and key not in conflicted_parameters else "review"
            report.add(level, "parameter_route", f"--{key} is {'excluded by this compatibility profile' if excluded else 'not yet verified'} for route {mode}. {spec.get('note', '')}".strip(), category="compatibility", token=token, parameter=key)
        if platform not in spec["platforms"]:
            # The legacy Discord syntax default is not a user-selected interface.
            if not platform_declared and key in RESOLUTIONS and spec["platforms"]:
                report.add("review", "resolution_platform_unknown", f"Confirm the platform for --{key}; documented on: {', '.join(spec['platforms'])}.", category="compatibility", token=token, parameter=key)
            else:
                report.add(severity, "parameter_platform", f"--{key} is not a documented {platform} text parameter in this manifest. {spec.get('note', '')}".strip(), category="compatibility", token=token, parameter=key)
        kind = spec["kind"]
        minimum = spec.get("min_values", 0 if kind in {"flag", "optional_text"} else 1)
        maximum = spec.get("max_values", 0 if kind == "flag" else 1 if kind in {"number", "ratio", "choice"} else None)
        if len(values) < minimum or (maximum is not None and len(values) > maximum):
            report.add(severity, "parameter_arity", f"--{key} requires {minimum} to {maximum if maximum is not None else 'many'} value(s); found {len(values)}. Text belongs before the suffix.", token=token, parameter=key)
            continue
        if kind == "number" and values:
            n = _numeric_value(values[0], spec.get("integer", False), report, key, trusted)
            if n is not None and (("min" in spec and n < Decimal(str(spec["min"]))) or ("max" in spec and n > Decimal(str(spec["max"])))):
                report.add(severity, "number_out_of_range", f"--{key} is outside the manifest range [{spec.get('min', '-unbounded')}, {spec.get('max', 'unbounded')}]." + (" Bounds need verification." if not trusted else ""), category="compatibility", token=values[0], parameter=key)
        elif kind == "ratio" and values:
            ratio = RATIO.fullmatch(values[0].raw) if not values[0].has_quotes else None
            if not ratio or any(int(p) == 0 for p in ratio.groups() if len(p) <= MAX_NUMBER_CHARS):
                report.add(severity, "invalid_ratio", f"--{key} needs a positive integer W:H ratio.", token=values[0], parameter=key)
            elif any(len(p) > MAX_NUMBER_CHARS for p in ratio.groups()):
                report.add("error", "numeric_reader_limit", "Ratio component exceeds the offline numeric limit.", token=values[0], parameter=key)
        elif kind == "choice" and any(v.has_quotes or v.raw not in spec["choices"] for v in values):
            report.add(severity, "invalid_choice", f"--{key} accepts only: {', '.join(spec['choices'])}.", token=token, parameter=key)
        elif kind == "references":
            references[spec["reference_role"]] += sum(_reference_value(v, spec, report, key, trusted, platform) for v in values)
        elif kind in {"text", "optional_text"}:
            if values and not any(v.value.strip() for v in values):
                report.add(severity, "empty_parameter_text", f"--{key} needs nonempty text.", token=token, parameter=key)
            if kind == "optional_text" and spec.get("note"):
                report.add("warning", "account_setting_unchecked", spec["note"], category="advice", token=token, parameter=key)
        if spec.get("value_role") == "profile_or_moodboard":
            for value in values:
                if _identifier_placeholder(value.value):
                    report.add("error", "placeholder_identifier", f"--{key} contains an unresolved profile/moodboard identifier, including when quoted.", category="reference", token=value, parameter=key)
    # Resolve dependencies only after the entire suffix (including aliases).
    seen_conflicts = set()
    for key, values in params.items():
        spec = registry.get(key)
        if not spec:
            continue
        severity = "error" if snapshot_verified and spec["verified"] else "review"
        token = param_tokens[key]
        for other in spec.get("conflicts", []):
            pair = frozenset((key, other))
            if other in params and pair not in seen_conflicts:
                seen_conflicts.add(pair)
                report.add(severity, "parameter_conflict", f"Conflicting parameters --{key} and --{other}.", category="compatibility", token=token, parameter=key)
        for other in spec.get("requires", []):
            if other not in params:
                report.add(severity, "missing_parameter_dependency", f"--{key} requires --{other}.", category="compatibility", token=token, parameter=key)
        role = spec.get("requires_reference")
        if role and not references[role]:
            report.add(severity, "missing_reference_role", f"--{key} requires an actual {role} reference in that role; other attachment types do not satisfy it.", category="reference", token=token, parameter=key)
        if spec.get("requires_text") and not text_tokens:
            report.add(severity, "reference_requires_text", f"--{key} requires descriptive text as well as its reference(s).", category="reference", token=token, parameter=key)
        if spec.get("incompatible_with_moodboards"):
            if known_moodboard:
                # This combination rule has its own verified source. In
                # particular, sv can remain unverified for unrelated reasons.
                report.add("error" if snapshot_verified else "review", "moodboard_parameter_conflict", f"--{key} is incompatible with the declared Moodboard reference(s).", category="compatibility", token=token, parameter=key)
            elif params.get("p") and p_kind is None:
                report.add("review", "profile_kind_unknown", f"--{key} cannot be checked against explicit --p values until their actual personalization/Moodboard type is known; do not infer it from the identifier.", category="compatibility", token=token, parameter=key)
        if spec["kind"] == "ratio":
            _check_ratio_bounds(values, spec, key, mode, params, settings["resolution"],
                                snapshot_verified and spec["verified"], report)
    enough_images = "allow_image_only_min" in route and references["inspiration"] >= route["allow_image_only_min"]
    if not text_tokens and (route.get("requires_text") or not enough_images):
        report.add("error" if route_verified else "review", "missing_description", "Provide descriptive text or the documented minimum inspiration images for an image-only route.", category="reference")
    if counts["style"] and not text_tokens and any(s.get("reference_role") == "style" and s.get("requires_text") for s in registry.values()):
        report.add("error" if route_verified else "review", "style_attachment_requires_text", "Web style attachments also require descriptive prompt text.", category="reference")
    role = route.get("requires_reference")
    for excluded_role in route.get("disallowed_reference_roles", []):
        if references[excluded_role]:
            report.add("error" if route_verified else "review", "reference_route_conflict", f"An {excluded_role} reference conflicts with route {mode}; choose the actual reference/model route.", category="compatibility")
    if role and not references[role]:
        report.add("error" if route_verified else "review", "missing_route_reference", f"Route {mode} requires an actual {role} reference; selecting the mode alone is insufficient.", category="reference")
    if role and "max_reference_count" in route and references[role] > route["max_reference_count"]:
        report.add("error" if route_verified else "review", "too_many_route_references", f"Route {mode} allows at most {route['max_reference_count']} {role} references, including the original image.", category="reference")
    expected = route.get("expected_version")
    if selected_version is not None and expected is not None and selected_version != expected:
        report.add("error" if route_verified else "review", "selected_version_mismatch", f"Actual Web selection differs from expected version {expected}.", category="compatibility")
    if selected_version is not None and expected is None:
        report.add("review", "selected_version_unchecked", "This route has no verified Web version selector mapping.", category="compatibility")
    if route.get("requires_explicit_version") and "v" not in params and not (platform == "web" and selected_version == expected and expected is not None):
        report.add("review", "version_unpinned", "Pin the documented --v value or assert the actual Web --selected-version; account defaults are not checked.", category="compatibility")
    report.details.update({"parameters": list(params), "reference_counts": references,
                           "web_attachment_counts": counts, "p_kind": p_kind})
    return report.result()


class LintArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def main(argv=None):
    parser = LintArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prompt", nargs="?", help="Prompt argument; prefer --file or --stdin for arbitrary text")
    parser.add_argument("--file", type=Path, help="UTF-8 prompt file; - means stdin")
    parser.add_argument("--stdin", action="store_true", help="Read UTF-8 prompt text from stdin")
    parser.add_argument("--manifest", type=Path, help="Explicit schema_version 1 compatibility manifest")
    parser.add_argument("--mode", default="v9", help="Manifest route (bundled: v9, edit)")
    parser.add_argument("--platform", choices=sorted(PLATFORMS), help="Interface; defaults to Discord syntax. State the platform for V9 Draft.")
    parser.add_argument("--selected-version", help="Assert the version actually selected in Web UI")
    parser.add_argument("--selected-resolution", choices=sorted(RESOLUTIONS), help="Actual Web Draft/SD/HD setting; omit when unknown")
    parser.add_argument("--selected-speed", choices=sorted(SPEEDS), help="Actual Web speed setting; omit when unknown")
    parser.add_argument("--inspiration-count", type=int, default=0, help="Actual Web inspiration attachments")
    parser.add_argument("--style-count", type=int, default=0, help="Actual Web style attachments")
    parser.add_argument("--edit-count", type=int, default=0, help="Actual Web edit references, including the original")
    parser.add_argument("--moodboard-count", type=int, default=0, help="Actual Web Moodboard references; not style images")
    parser.add_argument("--p-kind", choices=sorted(PROFILE_KINDS), help="Known type of actual explicit --p values; do not guess from IDs")
    parser.add_argument("--ui", action="store_true", help="Legacy --platform web; does not assert images/version")
    parser.add_argument("--inspiration", action="store_true", help="Legacy assertion of one actual Web inspiration image")
    parser.add_argument("--style-reference", action="store_true", help="Legacy assertion of one actual Web style image")
    args = parser.parse_args(argv)
    if sum((args.prompt is not None, args.file is not None, args.stdin)) != 1:
        parser.error("Supply exactly one of a prompt argument, --file PATH, or --stdin.")
    try:
        if args.stdin or args.file == Path("-"):
            raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
            if len(raw) > MAX_INPUT_BYTES:
                raise ValueError(f"Input exceeds the {MAX_INPUT_BYTES}-byte offline reader limit.")
            prompt = raw.decode("utf-8-sig")
        elif args.file is not None:
            prompt = _read_utf8(args.file, MAX_INPUT_BYTES)
        else:
            prompt = args.prompt
    except (OSError, UnicodeError, ValueError) as exc:
        report = Report()
        report.add("error", "input_read_error", f"Could not read prompt input: {exc}", category="input")
        result = report.result()
    else:
        result = lint(prompt, args.mode, args.inspiration, args.style_reference, args.ui,
                      platform=args.platform, inspiration_count=args.inspiration_count,
                      style_count=args.style_count, edit_count=args.edit_count,
                      selected_version=args.selected_version, manifest=args.manifest,
                      selected_resolution=args.selected_resolution, selected_speed=args.selected_speed,
                      p_kind=args.p_kind, moodboard_count=args.moodboard_count)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return {"pass": 0, "blocked": 1, "review": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
