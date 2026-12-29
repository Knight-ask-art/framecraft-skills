"""Render weighted flat cards and locally blended tone cards. Pillow required."""
import sys
import argparse,json,re
from pathlib import Path
from PIL import Image,ImageColor

BLEND_FRACTION = 0.20   # Each edge uses at most one fifth of its narrower band per side.
BLEND_MAX = 0.03        # A transition spans at most 6% of the canvas.
WINDOWS_RESERVED_NAMES = {
    'con', 'prn', 'aux', 'nul',
    *(f'com{i}' for i in range(1, 10)),
    *(f'lpt{i}' for i in range(1, 10)),
}


def palette(card):
    colors, weights = card.get('colors'), card.get('weights')
    if not isinstance(colors, list) or len(colors) < 2 or not all(isinstance(c, str) for c in colors):
        raise ValueError('provide at least two colors')
    if (not isinstance(weights, list) or len(weights) != len(colors)
            or any(type(w) is not int or w <= 0 for w in weights) or sum(weights) != 100):
        raise ValueError('weights must be one positive integer per color, totaling 100')
    return [ImageColor.getrgb(c)[:3] for c in colors], weights


def plan(cards, dest):
    """Check the whole catalog, including generated names, before replacing any output."""
    if not isinstance(cards, list) or not cards:
        raise ValueError('expected a nonempty list of cards')
    outputs = {}
    for index, card in enumerate(cards, 1):
        key = card.get('id') if isinstance(card, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r'[a-z][a-z0-9_-]*', key):
            raise ValueError(f'card {index}: expected a lowercase id, e.g. sample-v1')
        if key in WINDOWS_RESERVED_NAMES:
            raise ValueError(f'{key}: reserved Windows device name; rename card')
        try:
            palette(card)
        except ValueError as exc:
            raise ValueError(f'{key}: {exc}') from exc
        for suffix, tone in (('.png', False), ('-tone.png', True)):
            path = dest / (key + suffix)
            if path in outputs:
                raise ValueError(f'duplicate output: {path.name}; rename one card')
            outputs[path] = (card, tone)
    return outputs


def linear_srgb(byte):
    value = byte / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def encoded_srgb(value):
    encoded = 12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055
    return round(encoded * 255)


def tone_row(colors, weights, edges, width):
    half_spans = [min(BLEND_MAX, BLEND_FRACTION * min(a, b) / sum(weights))
                  for a, b in zip(weights, weights[1:])]
    linear = [tuple(linear_srgb(channel) for channel in color[:3]) for color in colors]
    row = []
    i = 0
    for x in range(width):
        t = x / max(1, width - 1)
        while i < len(half_spans) and t > edges[i + 1] + half_spans[i]:
            i += 1
        if i < len(half_spans) and t >= edges[i + 1] - half_spans[i]:
            half = half_spans[i]
            u = (t - edges[i + 1] + half) / (2 * half)
            u = u * u * (3 - 2 * u)  # Ease both ends into a constant-color plateau.
            row.append(tuple(encoded_srgb(a + (b - a) * u)
                             for a, b in zip(linear[i], linear[i + 1])))
        else:
            row.append(colors[i])
    return row


def render(card, width=1000, height=400, tone=False):
    colors, weights = palette(card)
    total = sum(weights)
    edges = [0.]
    for w in weights:
        edges.append(edges[-1] + w / total)
    if tone:
        row = tone_row(colors, weights, edges, width)
    else:
        row = [next((color for color, edge in zip(colors, edges[1:]) if x / max(1, width - 1) < edge),
                    colors[-1]) for x in range(width)]
    im = Image.new('RGB', (width, height))
    im.putdata(row * height)
    return im
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog',type=Path,default=Path(__file__).resolve().parents[1]/'assets/cards.json')
    p.add_argument('--destination',type=Path)
    p.add_argument('--force',action='store_true');a=p.parse_args()
    dest=a.destination or a.catalog.parent
    try:
        cards = json.loads(a.catalog.read_text(encoding='utf-8-sig'))
        outputs = plan(cards, dest)
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    if not a.force and any(x.exists() for x in outputs):p.error('output exists; use --force')
    dest.mkdir(parents=True,exist_ok=True)
    for path, (card, tone) in outputs.items():
        render(card, tone=tone).save(path)
if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    main()
