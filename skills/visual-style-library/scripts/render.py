"""Render weighted flat cards and continuous gradients. Pillow required."""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse,json,re
from pathlib import Path
from PIL import Image,ImageColor


def palette(card):
    colors, weights = card.get('colors'), card.get('weights')
    if not isinstance(colors, list) or len(colors) < 2 or not all(isinstance(c, str) for c in colors):
        raise ValueError('provide at least two colors')
    if (not isinstance(weights, list) or len(weights) != len(colors)
            or any(type(w) is not int or w <= 0 for w in weights) or sum(weights) != 100):
        raise ValueError('weights must be one positive integer per color, totaling 100')
    return [ImageColor.getrgb(c) for c in colors], weights


def plan(cards, dest):
    """Check the whole catalog, including generated names, before replacing any output."""
    if not isinstance(cards, list) or not cards:
        raise ValueError('expected a nonempty list of cards')
    outputs = {}
    for index, card in enumerate(cards, 1):
        key = card.get('id') if isinstance(card, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r'[a-z][a-z0-9_-]*', key):
            raise ValueError(f'card {index}: expected a lowercase id, e.g. sample-v1')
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


def render(card, width=1000,height=400,tone=False):
    colors, weights = palette(card)
    total=sum(weights); edges=[0.]
    for w in weights:edges.append(edges[-1]+w/total)
    centers=[(edges[i]+edges[i+1])/2 for i in range(len(colors))]
    # Stretch centers onto [0,1], so every interior column interpolates.
    stops=[(v-centers[0])/(centers[-1]-centers[0]) for v in centers]
    row=[]
    for x in range(width):
        t=x/(width-1)
        if tone:
            i=next((i for i in range(len(stops)-1) if t<=stops[i+1]),len(stops)-2)
            u=(t-stops[i])/(stops[i+1]-stops[i]);u=u*u*(3-2*u)
            rgb=tuple(round(a+(b-a)*u) for a,b in zip(colors[i],colors[i+1]))
        else:
            i=next((i for i in range(len(colors)) if t<edges[i+1]),len(colors)-1);rgb=colors[i]
        row.append(rgb)
    im=Image.new('RGB',(width,height));im.putdata(row*height);return im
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
if __name__=='__main__':main()
