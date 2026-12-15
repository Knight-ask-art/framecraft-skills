#!/usr/bin/env python3
"""v0.5.1 display-image role evidence and bounded relation checks; no physical inference."""
import argparse
import json
import math
from pathlib import Path
from image_evidence import measure

METRICS = {
    'L50': ('oklab_L', 'p50'), 'L95': ('oklab_L', 'p95'),
    'C50': ('oklab_chroma', 'p50'), 'a50': ('oklab_a', 'p50'),
    'b50': ('oklab_b', 'p50'), 'tail': ('highlight_tail',),
    'bright_fraction': ('bright_fraction',),
    'bright_neutral_fraction': ('bright_neutral_fraction',),
}

def finite(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


def get_value(r, metric):
    for k in METRICS[metric]:
        r = r.get(k) if isinstance(r, dict) else None
    return r if finite(r) else None


def audit(source, candidate, source_regions, candidate_regions, pairs):
    a = measure(source, source_regions); b = measure(candidate, candidate_regions)
    if a['sha256'] == b['sha256']:
        raise ValueError('identical source/candidate')
    if not isinstance(pairs, list):
        raise ValueError('pairs must be a list')
    seen = set(); results = []
    for p in pairs:
        required = {'id', 'a', 'b', 'metric', 'min_source_gap', 'min_retained', 'max_retained', 'critical', 'comparable', 'reason'}
        if not isinstance(p, dict) or set(p) != required:
            raise ValueError('invalid pair fields')
        if not all(isinstance(p[k], str) and p[k].strip() for k in ('id','a','b','reason')) or p['id'] in seen or p['a']==p['b']:
            raise ValueError('unique ID, distinct roles, reason required')
        seen.add(p['id'])
        if p['metric'] not in METRICS or type(p['critical']) is not bool or type(p['comparable']) is not bool:
            raise ValueError('invalid metric or flags')
        lo, hi, minimum = (p[k] for k in ('min_retained','max_retained','min_source_gap'))
        if not all(finite(x) for x in (lo,hi,minimum)) or not 0 < lo <= 1 <= hi or not 0 < minimum <= 1:
            raise ValueError('require 0 < min_retained <= 1 <= max_retained and positive min_source_gap')
        vals = [[get_value(d['regions'].get(p[k],{}),p['metric']) for k in ('a','b')] for d in (a,b)]
        gaps = [v[0]-v[1] if None not in v else None for v in vals]
        ratio = None
        if not p['comparable'] or None in gaps: status='pending_noncomparable_or_missing'
        elif abs(gaps[0]) < minimum: status='pending_weak_source'
        else:
            ratio=gaps[1]/gaps[0]
            status='reversed' if ratio<0 else 'weakened' if ratio<lo else 'exaggerated' if ratio>hi else 'within_review_bounds'
        results.append(dict(p,source_values=vals[0],candidate_values=vals[1],source_gap=gaps[0],candidate_gap=gaps[1],retained_ratio=ratio,status=status))
    return {'status':'diagnostic_only','source_sha256':a['sha256'],'candidate_sha256':b['sha256'],'source':a,'candidate':b,'relations':results,'critical_alerts':[r['id'] for r in results if r['critical'] and r['status']!='within_review_bounds'],'limitations':['Manual roles must be independently inspected and judged comparable. Missing/noncomparable critical evidence remains pending.','Bounds are reviewer-defined, preferably before generation, not universal tolerances.','OKLab a/b axes and neutral fractions are display color descriptors, not physical hue of a lamp, Kelvin or scene radiance.','Highlight percentiles do not determine BRDF or highlight edge shape. Do not infer grain, sharpness, exposure or aesthetic quality from these statistics.']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source');p.add_argument('candidate');p.add_argument('--source-regions',required=True);p.add_argument('--candidate-regions',required=True);p.add_argument('--pairs',required=True)
    args=p.parse_args()
    try:
        out=audit(args.source,args.candidate,args.source_regions,args.candidate_regions,json.loads(Path(args.pairs).read_text(encoding='utf-8')))
        print(json.dumps(out,ensure_ascii=False,indent=2));return 0
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as e:
        print(str(e),file=__import__('sys').stderr);return 1

if __name__=='__main__':raise SystemExit(main())
