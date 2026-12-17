#!/usr/bin/env python3
"""Front-load three agent-verified independent clauses in a V9 generation draft.

Offline only. Use --file or --stdin and --front CAMERA OCCLUSION ACTION with
verbatim English clauses separated in the draft by "; ". The caller, not a
keyword detector, establishes their roles. No inference about model weights.
Exit 0: candidate for semantic review; 1: blocked; 2: hold the original.
"""
from __future__ import annotations

import re

from lint_prompt import Report, is_url, lint, prompt_parser, run_cli, tokenize

ROLES = ("camera", "occlusion", "action")
BUDGET = 25
FILLERS = ("masterpiece", "best quality")
WORD = re.compile(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*")
QUOTED = re.compile(r'"[^"]*"')
# Fail closed on common ordering / layout locks, not a semantic classifier.
LOCK = re.compile(
    r"\b(?:symmetr\w*|axial|bilateral|head-on|front-on|balance[d]?|"
    r"(?<!off-)(?<!off )(?:center(?:ed)?|centre[ds]?)|central(?:ly)?|mirror[- ]image|"
    r"then|before|after|next|previous|until|while|unless|except|not|never|without|only|"
    r"former|latter|respectively|it|its|he|his|him|she|her|they|them|their|"
    r"this|that|these|those|same|above-mentioned)\b", re.I
)


def _split(body):
    # Mask literal artwork before locating boundaries; never split a quotation.
    plain = QUOTED.sub(lambda m: " " * len(m[0]), body)
    if not plain.isascii() or re.search(r"""[^ A-Za-z0-9;',.\-]|(?<!\w)'|'(?!\w)""", plain):
        return None
    if LOCK.search(plain) or re.search(r";(?! )", plain):
        return None
    parts = []
    start = 0
    for separator in re.finditer("; ", plain):
        parts.append(body[start:separator.start()])
        start = separator.end()
    parts.append(body[start:])
    if any(not p or p != p.strip() or not WORD.search(p) or
           re.match(r"(and|or|but|which|whose|who)\b", p, re.I) for p in parts):
        return None
    return parts


def _positions(parts, front):
    """One-based inclusive English word ranges, not model token positions."""
    result = {}
    count = 0
    for part in parts:
        size = len(WORD.findall(part))
        if part in front:
            result[ROLES[front.index(part)]] = [count + 1, count + size]
        count += size
    return result


def compile_prompt(prompt, *, front=None, trim_repeat=None, **settings):
    source = lint(prompt, **settings)
    result = {"status": "review", "scope": "offline", "runtime_verified": False,
              "prompt": None, "source_lint": source, "budget_words": BUDGET}

    def hold(reason, status="review"):
        return dict(result, reason=reason, status=status)

    if source["status"] != "pass":
        return hold("source_lint", source["status"])
    if source["mode"] != "v9" or settings.get("manifest") is not None:
        return hold("bundled_v9_generation_only")
    if (not isinstance(front, (list, tuple)) or len(front) != 3 or
            not all(isinstance(x, str) for x in front) or len(set(front)) != 3):
        return hold("need_three_distinct_roles")
    # The very same lexical boundaries as lint: freeze URL prefix and suffix.
    body = []
    for token in tokenize(prompt, Report()):
        if token.parameter_candidate:
            break
        if body or not is_url(token.raw):
            body.append(token)
    if not body:
        return hold("no_descriptive_body")
    start, end = body[0].start, body[-1].end
    parts = _split(prompt[start:end])
    if not parts or any(parts.count(x) != 1 or x.lower() in FILLERS for x in front):
        return hold("need_independent_unambiguous_clauses")
    # Never cross an artwork clause, even when it contains punctuation/flags.
    last = max(parts.index(x) for x in front)
    if any('"' in x for x in parts[:last + 1]):
        return hold("protected_literal")
    result["before"] = _positions(parts, front)
    trim = set(trim_repeat or ())
    if not trim.issubset(FILLERS) or any(parts.count(x) < 2 for x in trim):
        return hold("trim_requires_explicit_repeated_filler")
    ordered = list(front)
    removed = []
    for part in parts:
        if part in front:
            continue
        if part in trim and part in ordered:
            removed.append(part)
        else:
            ordered.append(part)
    result["after"] = _positions(ordered, front)
    if result["after"]["action"][1] > BUDGET:
        return hold("shorten_priority_clauses_without_truncating")
    candidate = prompt[:start] + "; ".join(ordered) + prompt[end:]
    check = result["candidate_lint"] = lint(candidate, **settings)
    if check["status"] != "pass":
        return hold("candidate_lint", check["status"])
    locks = ("mode", "platform", "parameters", "reference_counts", "web_attachment_counts",
             "settings", "p_kind")
    if any(check[key] != source[key] for key in locks):
        return hold("route_changed")
    return dict(result, status="pass", prompt=candidate, removed=removed)


def main(argv=None):
    parser = prompt_parser(__doc__)
    parser.allow_abbrev = False
    parser.add_argument("--front", nargs=3, metavar=("CAMERA", "OCCLUSION", "ACTION"),
                        help="Three exact, independently movable clauses, in priority order")
    parser.add_argument("--trim-repeat", action="append", choices=FILLERS,
                        help="Only for an explicitly disposable repeated standalone filler; keeps first")
    return run_cli(parser, compile_prompt, argv)


if __name__ == "__main__":
    raise SystemExit(main())
