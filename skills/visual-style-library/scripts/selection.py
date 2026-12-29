"""Deterministic constraints and diagnostics for the bundled palette selector."""
import json
import re


TERM_GROUPS = {"intents", "locks", "facts", "effects"}


def read_terms(path):
    terms = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(terms, dict) or set(terms) != TERM_GROUPS:
        raise ValueError("invalid selection vocabulary groups")
    for group, entries in terms.items():
        if not isinstance(entries, dict) or not entries or not all(
                isinstance(key, str) and key and isinstance(label, str) and label.strip()
                for key, label in entries.items()):
            raise ValueError(f"invalid {group} vocabulary")
    return terms


def choices(values, vocabulary, name):
    if not isinstance(values, list) or any(not isinstance(v, str) or v not in vocabulary for v in values):
        raise ValueError(f"invalid {name}; read catalog.py terms for valid values")
    if len(values) != len(set(values)):
        raise ValueError(f"duplicate {name}")
    return set(values)


def validate(card, terms):
    key = card["id"]
    decision = card["selection"].get("decision")
    if not isinstance(decision, dict) or set(decision) - {"intent", "also", "supports", "requires", "effects"}:
        raise ValueError(f"{key}: invalid decision metadata")
    intent = decision.get("intent")
    if not isinstance(intent, str) or intent not in terms["intents"]:
        raise ValueError(f"{key}: unknown intent")
    if intent in choices(decision.get("also", []), terms["intents"], f"{key}.also"):
        raise ValueError(f"{key}: the primary intent must not repeat")
    for field, group in (("supports", "locks"), ("requires", "facts"), ("effects", "effects")):
        choices(decision.get(field), terms[group], f"{key}.{field}")
    if not decision["supports"]:
        raise ValueError(f"{key}: expected explicit protection scope")


def brief(data, tasks, media, terms):
    fields = {"task", "medium", "intent", "locks", "facts", "without", "reject"}
    if not isinstance(data, dict) or data.keys() - fields:
        raise ValueError("expected one structured brief with only task, medium, intent, locks, facts, without, reject")
    for key, allowed in (("task", tasks), ("medium", media), ("intent", terms["intents"])):
        value = data.get(key)
        if value is not None and (not isinstance(value, str) or value not in allowed):
            raise ValueError(f"unknown {key}: {value}")
    for key, name in (("locks", "locks"), ("facts", "facts"), ("without", "facts"), ("reject", "effects")):
        choices(data.get(key, []), terms[name], key)
    if set(data.get("facts", [])) & set(data.get("without", [])):
        raise ValueError("same fact cannot be both confirmed and explicitly absent")
    return data


def relative_luminance(color):
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
        raise ValueError("expected an #RRGGBB swatch")
    s = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    channels = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in s]
    return sum(w * v for w, v in zip((0.2126, 0.7152, 0.0722), channels))


def diagnose(card):
    # These are card design measurements only. They do not score the source or a generated image.
    weights = card["weights"]
    pairs = [{"hex": c, "weight": w, "nominal_pixels_1000": w * 10,
              "srgb_y": round(relative_luminance(c), 5)} for c, w in zip(card["colors"], weights)]
    light = sorted(pairs, key=lambda p: p["srgb_y"])
    return {
        "scope": "reference_card_only", "swatches": pairs,
        "largest": [p["hex"] for p in pairs if p["weight"] == max(weights)],
        "smallest": [p["hex"] for p in pairs if p["weight"] == min(weights)],
        "darkest": light[0]["hex"], "lightest": light[-1]["hex"],
        "luminance_span": round(light[-1]["srgb_y"] - light[0]["srgb_y"], 5),
    }


def material_scope(card, request):
    # The normal gloss card can put a band into a reflection. When the product
    # is confirmed opaque we can instead leave it intact and use only the drape.
    without = request.get("without", [])
    if (card["id"] != "pack-gloss" or "material" not in request.get("locks", [])
            or "translucent-pack" not in without or "colored-background" in without
            or {"colored-glass", "white-background"}.intersection(request.get("facts", []))):
        return card, {}
    s = card["selection"]
    d = s["decision"]
    scoped = {**s, "use": "不透明镜面包装与侧幕分开，保留印字和品牌色。",
              "balance": "暗灰只给已有且获准调整的侧幕。保留包装原色、表面纹理与原有镜面亮带，不向反射里加色。",
              "decision": {**d, "supports": [*d["supports"], "material"],
                           "effects": [*d["effects"], "background-only"]}}
    return {**card, "selection": scoped}, {"confirmed_absences": ["translucent-pack"]}


def assess(card, request):
    scoped, _ = material_scope(card, request)
    s = scoped["selection"]
    d = s["decision"]
    q = request
    reasons = []

    def check(code, values):
        if values:
            reasons.append({"code": code, "values": sorted(values)})

    if q["medium"] not in s["media"]:
        check("unsupported_medium", [q["medium"]])
    if q["intent"] not in [d["intent"], *d.get("also", [])]:
        check("wrong_visual_job", [d["intent"]])
    elif (s["task"] == "graphic" and "stable-type-zone" in d["requires"]
          and "light-background" in d["effects"] and "dark-info-plate" in q.get("facts", [])):
        # The text bed itself must be dark, not necessarily the surrounding image.
        check("conflicting_fact", ["dark-info-plate"])
    elif (s["task"] == "value" and "dark-background" in d["effects"]
          and "white-background" in q.get("facts", [])):
        # A pale delivery backdrop rules out dark ground for the value study.
        # It need not be pure white, nor forbid a separate dark title plate.
        check("conflicting_fact", ["white-background"])
    check("unprotected_lock", set(q.get("locks", [])) - set(d["supports"]))
    absent = set(d["requires"]) & set(q.get("without", []))
    # Approval implies a usable backdrop. Its explicit absence overrides that
    # claim; mere presence cannot establish permission in the opposite direction.
    if "arc-background-approved" in d["requires"] and "colored-background" in q.get("without", []):
        absent.add("colored-background")
    # Colored glass implies transmission. Neither it nor the gloss alternative
    # may override an explicit contradictory statement of opacity.
    if ("material" in q.get("locks", []) and "colored-glass" in d["requires"]
            and "translucent-pack" in q.get("without", [])):
        absent.add("translucent-pack")
    check("explicitly_absent_fact", absent)
    check("unconfirmed_fact", set(d["requires"]) - set(q.get("facts", [])) - set(q.get("without", [])))
    check("excluded_effect", set(d["effects"]) & set(q.get("reject", [])))
    return reasons


def pick(cards, by_id, request, bundle):
    missing = [key for key in ("task", "medium", "intent") if not request.get(key)]
    if missing:
        return {"status": "needs_evidence", "missing": missing, "recommendation": None,
                "matches": [], "excluded": []}
    scoped = [c for c in cards if c["selection"]["task"] == request["task"]]
    matches, excluded = [], []
    for card in scoped:
        reasons = assess(card, request)
        if reasons:
            excluded.append({"id": card["id"], "reasons": reasons})
            continue
        near = card["selection"]["near"]
        neighbor = by_id[near["id"]]
        neighbor_reasons = assess(neighbor, request)
        if neighbor["selection"]["task"] != request["task"]:
            neighbor_reasons.insert(0, {"code": "different_primary_task",
                                        "values": [neighbor["selection"]["task"]]})
        competing = []
        for other in scoped:
            if other is card:
                continue
            blocked = assess(other, request)
            if blocked and not any(r["code"] in ("wrong_visual_job", "unsupported_medium") for r in blocked):
                # Compare a tempting, evidenced case before one whose whole premise remains unknown.
                confirmed = set(other["selection"]["decision"]["requires"]) & set(request.get("facts", []))
                competing.append((-len(confirmed), sum(len(r["values"]) for r in blocked),
                                  other["id"] != near["id"], other["id"], blocked))
        strongest = min(competing) if competing else None
        selected, scope_evidence = material_scope(card, request)
        matches.append({
            **bundle(selected), "ratio_diagnostic": diagnose(card),
            "decisive_evidence": {"intent": request["intent"], "medium": request["medium"],
                                  "confirmed_facts": card["selection"]["decision"]["requires"],
                                  **scope_evidence,
                                  "protected_locks": request.get("locks", [])},
            "nearest_alternative": {**near, "reasons": neighbor_reasons},
            "constraint_comparison": {"id": strongest[3], "reasons": strongest[4]} if strongest else None,
        })
    if len(matches) == 1:
        status = "one_match"
    elif matches:
        status = "needs_choice"
    elif any(all(r["code"] == "unconfirmed_fact" for r in item["reasons"]) for item in excluded):
        status = "needs_evidence"
    else:
        status = "no_safe_match"
    return {"status": status, "recommendation": matches[0]["id"] if len(matches) == 1 else None,
            "matches": matches, "excluded": excluded}
