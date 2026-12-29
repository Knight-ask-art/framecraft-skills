#!/usr/bin/env python3
"""Export one approved bundled card as a creative full-range BT.709 RGB .cube."""
import argparse
from decimal import Decimal as D, localcontext
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import catalog


def palette(key):
    terms = catalog.selection.read_terms(catalog.ROOT / "assets/selection-terms.json")
    _, cards = catalog.load_cards(terms)
    if key not in cards:
        raise ValueError("unknown card id; use catalog.py list")
    return cards[key]


def encoded(byte):
    # sRGB design swatches and SDR BT.709 share primaries, not transfer curves.
    x = D(byte) / 255
    linear = x / D("12.92") if x <= D("0.04045") else ((x + D("0.055")) / D("1.055")) ** D("2.4")
    if linear < D("0.018"):
        return D("4.5") * linear
    return D("1.099") * linear ** D("0.45") - D("0.099")


def luma(rgb):
    r, g, b = rgb
    return (2126 * r + 7152 * g + 722 * b) / 10000


def anchors(card):
    colors = [tuple(map(encoded, bytes.fromhex(c[1:]))) for c in card["colors"]]

    def centroid(bright):
        # A small floor keeps either centroid defined even for a pure black/white card.
        weights = [w * (D("0.01") + (luma(c) if bright else 1 - luma(c)) ** 2)
                   for w, c in zip(card["weights"], colors)]
        return tuple(sum(x * w for x, w in zip(channel, weights)) / sum(weights)
                     for channel in zip(*colors))

    return centroid(False), centroid(True), all(r == g == b for r, g, b in colors)


def cube(card, size, strength):
    with localcontext() as context:
        context.prec = 36
        dark, light, gray = anchors(card)
        # Blend a small, smooth cubic departure from identity. Even inverted
        # swatch channels cannot reverse the curve: F' >= 1 - 4 * mix >= 0.2.
        mix = strength / 5
        desaturate = strength if gray else strength * D("0.06")

        def channel(x, y, a, b):
            t = x + (y - x) * desaturate
            u = 1 - t
            look = 3 * u * t * (u * a + t * b) + t ** 3
            return f"{t + mix * (look - t):.9f}"

        rows = ['# Framecraft v1 BT709 RGB full', f'TITLE "{card["id"]} {strength:.3f}"',
                f"LUT_3D_SIZE {size}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
        grid = [D(i) / (size - 1) for i in range(size)]
        for b in grid:
            for g in grid:
                for r in grid:  # .cube: red changes fastest
                    rgb = r, g, b
                    y = luma(rgb)
                    rows.append(" ".join(channel(x, y, a, z) for x, a, z in zip(rgb, dark, light)))
        return ("\n".join(rows) + "\n").encode("utf-8")


def publish_new_file(staged, dest, payload):
    """Create-only publication; never replace an existing file or symlink."""
    try:
        os.link(staged, dest)
        return
    except FileExistsError as exc:
        raise ValueError("destination already exists; no overwrite") from exc
    except OSError as exc:
        if os.path.lexists(dest):
            raise ValueError("destination already exists; no overwrite") from exc
        # Some restricted sandboxes and filesystems deny hard links (EPERM/EACCES
        # or Windows winerror 1/5/50/1142). Fall back only to create-only open.
    flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    try:
        fd = os.open(dest, flags, 0o644)
    except FileExistsError as exc:
        raise ValueError("destination already exists; no overwrite") from exc
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
    except BaseException:
        try:
            os.unlink(dest)
        except OSError:
            pass
        raise


def publish(name, payload):
    path = Path(name)
    if (path.suffix.lower() != ".cube" or any(c in name for c in "\x00\r\n")
            or name.replace("\\", "/").startswith("//") or "://" in name
            or (":" in name[len(path.drive):] if os.name == "nt"
                else re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", name))):
        raise ValueError("choose a new local .cube path (use ./ for colon names resembling a protocol)")
    dest = path.parent.resolve(strict=True) / path.name
    if dest.as_posix().startswith("//") or os.path.lexists(dest):
        raise ValueError("choose an unused local .cube destination; no overwrite")
    with tempfile.TemporaryDirectory(prefix="lut-", dir=dest.parent) as work:
        staged = Path(work) / "look.cube"
        staged.write_bytes(payload)
        publish_new_file(staged, dest, payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--card", required=True, help="one bundled catalog id")
    parser.add_argument("--size", type=int, choices=(17, 33), default=33)
    parser.add_argument("--strength", default="0.6", help="0..1, up to three decimal places; 0 = identity")
    parser.add_argument("-o", "--output", required=True, help="new local .cube file (POSIX: use ./look:v1.cube for a name resembling a protocol)")
    args = parser.parse_args()
    if not re.fullmatch(r"0(?:\.[0-9]{1,3})?|1(?:\.0{1,3})?", args.strength):
        raise ValueError("strength must be 0..1 with up to three decimal places")
    strength = D(args.strength)
    card = palette(args.card)
    payload = cube(card, args.size, strength)
    publish(args.output, payload)
    return dict(status="written", card=args.card, size=args.size, samples=args.size ** 3,
                strength=f"{strength:.3f}", domain="BT709 RGB full", order="red-fastest",
                sha256=hashlib.sha256(payload).hexdigest(), output=args.output)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (OSError, RuntimeError, ValueError) as error:
        print(json.dumps(dict(status="hold", reason=str(error)), ensure_ascii=False))
        sys.exit(2)
