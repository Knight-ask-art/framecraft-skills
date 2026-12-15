"""Render weighted flat cards and continuous gradients. Pillow required."""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse,json
from pathlib import Path
from PIL import Image,ImageColor
def render(card, width=1000,height=400,tone=False):
    colors=[ImageColor.getrgb(x) for x in card['colors']]
    weights=card['weights']
    if len(colors)!=len(weights) or len(colors)<2 or any(x<=0 for x in weights):raise ValueError('invalid palette')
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
    cards=json.loads(a.catalog.read_text(encoding='utf-8'))
    paths=[dest/(c['id']+s+'.png') for c in cards for s in ('','-tone')]
    if not a.force and any(x.exists() for x in paths):p.error('output exists; use --force')
    dest.mkdir(parents=True,exist_ok=True)
    for c in cards:
        for tone in (False,True):render(c,tone=tone).save(dest/(c['id']+('-tone' if tone else '')+'.png'))
if __name__=='__main__':main()
