#!/usr/bin/env python3
"""Report descriptive raster diagnostics, not artistic quality or acceptance."""
import argparse
import hashlib
import json
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageFilter
except ImportError:
    raise SystemExit('Optional diagnostics require Pillow. Install it or use visual inspection; do not skip the visual gate.')


def analyze(path):
    with Image.open(path) as original:
        original.load()
        w, h = original.size
        rgba = original.convert('RGBA')
        alpha = rgba.getchannel('A')
        alpha_hist = alpha.histogram()
        n = w * h
        # Composite against the requested white field for visible-pixel measures.
        white = Image.new('RGBA', rgba.size, (255, 255, 255, 255))
        rgb = Image.alpha_composite(white, rgba).convert('RGB')
    r, g, b = rgb.split()
    spread = ImageChops.subtract(ImageChops.lighter(ImageChops.lighter(r,g),b), ImageChops.darker(ImageChops.darker(r,g),b))
    gray = rgb.convert('L')
    hist = gray.histogram()
    dark = gray.point(lambda v: 255 if v <= 48 else 0)
    # Erosion finds centers of dark regions thicker than a few pixels. Thick intentional
    # strokes can trigger it too; neither this nor a histogram distinguishes shading.
    core = dark.filter(ImageFilter.MinFilter(5))
    pct = lambda k: round(100*k/n, 4)
    return {
        'file': str(path), 'sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        'width': w, 'height': h, 'aspect_ratio': round(w/h, 6),
        'transparent_pixels_pct': pct(sum(alpha_hist[:255])),
        'near_white_luma_250_255_pct': pct(sum(hist[250:])),
        'near_black_luma_0_48_pct': pct(sum(hist[:49])),
        'intermediate_luma_49_249_pct': pct(sum(hist[49:250])),
        'channel_spread_over_12_pct': pct(sum(spread.histogram()[13:])),
        'dark_core_5px_pct': pct(core.histogram()[255]),
        'interpretation': 'Descriptive pixel statistics only. Intermediate pixels can be antialiasing; dark cores can be intentional strokes. No metric proves scene match, absence of figures, realistic geometry, lighting neutrality or production readiness. Inspect visually.'
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images', nargs='+', type=Path)
    args = parser.parse_args()
    print(json.dumps([analyze(p) for p in args.images], indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
