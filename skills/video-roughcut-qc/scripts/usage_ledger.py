"""Read one local JSON ledger. No billing calls, files written or inferred charges."""
import argparse
import json
from fractions import Fraction
from pathlib import Path


def quantity(value):
    if isinstance(value, bool) or not isinstance(value, (str, float, int)):
        raise ValueError("expected seconds or an amount")
    number = Fraction(str(value))
    if number < 0:
        raise ValueError("negative amount or duration")
    return number


def summarize(data):
    if not isinstance(data, dict) or not isinstance(data.get("attempts"), list) or not data["attempts"]:
        raise ValueError("expected a non-empty attempts list")
    currency = data.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("one currency is required per ledger")
    counts = dict(completed=0, rejected=0, failed=0, pending=0)
    seen = set()
    generated = selected = used = paid = quoted = Fraction(0)
    missing, assets = [], []
    quotes_complete = True
    for row in data["attempts"]:
        if not isinstance(row, dict):
            raise ValueError("invalid attempt")
        name, status = row.get("id"), row.get("status")
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError("each attempt needs a unique id")
        seen.add(name)
        if not isinstance(status, str) or status not in counts:
            raise ValueError(f"{name}: invalid status")
        if row.get("currency", currency) != currency:
            raise ValueError("split different currencies into separate ledgers")
        counts[status] += 1
        if row.get("net_paid") is None or status == "pending":
            missing.append(name)
        else:
            paid += quantity(row["net_paid"])
        if status != "completed":
            if quantity(row.get("source_s", 0)) or quantity(row.get("used_s", 0)) or row.get("asset"):
                raise ValueError(f"{name}: only completed clips can contribute footage")
            continue
        source, adopted = quantity(row.get("source_s")), quantity(row.get("used_s"))
        if not source or adopted > source:
            raise ValueError(f"{name}: require 0 <= used_s <= source_s and positive source_s")
        generated += source
        used += adopted
        if adopted:
            selected += source
        if row.get("asset"):
            assets.append(name)
        if row.get("quote") is None:
            quotes_complete = False
        else:
            quoted += quantity(row["quote"])

    def ratio(numerator, denominator):
        return round(float(numerator / denominator), 8) if denominator else None

    # Pending attempts may still return video. Keep denominators scoped to received clips.
    return {
        "currency": currency, "counts": counts, "asset_sources": assets,
        "generated_s": float(generated), "selected_source_s": float(selected), "used_s": float(used),
        "batch_utilization": ratio(used, generated), "selected_utilization": ratio(used, selected),
        "completed_quote": float(quoted) if quotes_complete and generated else None,
        "unsettled": missing, "net_paid": None if missing else float(paid),
        "cost_per_used_second": None if missing else ratio(paid, used),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        report = summarize(json.loads(args.ledger.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError, ZeroDivisionError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
