#!/usr/bin/env python3
"""Compile a single environment shot and check local evidence; never score artistic quality."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

MODES = {'create', 'convert', 'repair', 'relight'}
PROFILES = {'structural', 'design-detail'}
GATES = ('deliverable', 'scene', 'occupancy', 'composition', 'geometry', 'finish', 'utility')
STATUSES = {'pass', 'provisional', 'fail', 'uncertain'}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda: f.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def scalar(x, field, limit=1200):
    if not isinstance(x, str) or not x.strip() or len(x) > limit or '\n' in x or '\r' in x:
        raise ValueError('Invalid single-line field: ' + field)
    return x.strip()


def items(x, field, low=0, high=10):
    if not isinstance(x, list) or not low <= len(x) <= high:
        raise ValueError('Invalid number of entries: ' + field)
    return [scalar(s, field, 400) for s in x]


def image_size(path):
    from PIL import Image
    with Image.open(path) as im:
        size = im.size
        im.verify()
    return list(size)


def validate(c, directory):
    if not isinstance(c, dict):
        raise ValueError('Contract must be an object.')
    required = {'case', 'mode', 'scene', 'camera', 'aspect', 'landmarks', 'geometry'}
    allowed = required | {'preserve', 'exclude', 'profile', 'source', 'repair_focus', 'look'}
    if required - c.keys() or c.keys() - allowed:
        raise ValueError('Missing or unknown shot fields: ' + str(sorted((required-c.keys()) | (c.keys()-allowed))))
    if not isinstance(c['case'], str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', c['case']):
        raise ValueError('Invalid case ID.')
    mode = c['mode']
    if mode not in MODES:
        raise ValueError('Unknown mode.')
    ratio = c['aspect']
    if not isinstance(ratio, list) or len(ratio) != 2 or any(type(a) is not int or not 1 <= a <= 100 for a in ratio):
        raise ValueError('Aspect must be two positive integers <=100.')
    q = dict(c)
    for field in ('scene', 'camera'):
        q[field] = scalar(c[field], field)
    q['landmarks'] = items(c['landmarks'], 'landmarks', 1, 8)
    q['geometry'] = items(c['geometry'], 'geometry', 1, 8)
    q['preserve'] = items(c.get('preserve', []), 'preserve')
    q['exclude'] = items(c.get('exclude', []), 'exclude')
    q['profile'] = c.get('profile', 'structural')
    if q['profile'] not in PROFILES:
        raise ValueError('Invalid line profile.')
    if mode == 'relight':
        if 'profile' in c:
            raise ValueError('Relight cannot request a line-art profile.')
        q['look'] = scalar(c.get('look'), 'look')
    elif 'look' in c:
        raise ValueError('Lighting/look belongs only in relight, not a line-art request.')
    if mode == 'repair':
        q['repair_focus'] = scalar(c.get('repair_focus'), 'repair_focus')
    elif 'repair_focus' in c:
        raise ValueError('Repair focus belongs only in repair mode.')
    if mode == 'create':
        if 'source' in c:
            raise ValueError('Create must not inherit a previous image.')
        q['source'] = None
    else:
        s = c.get('source')
        if not isinstance(s, dict) or set(s) != {'path', 'sha256', 'role'}:
            raise ValueError('Actual source path, SHA256 and role are required.')
        role = {'convert': 'original', 'repair': 'historical-best', 'relight': 'lineart'}[mode]
        if s['role'] != role:
            raise ValueError('Wrong source role: expected ' + role)
        p = (Path(directory) / scalar(s['path'], 'source.path', 4096)).resolve()
        if not p.is_file() or s['sha256'] != digest(p):
            raise ValueError('Missing or changed source bytes.')
        size = image_size(p)
        if abs((size[0] / size[1]) / (ratio[0] / ratio[1]) - 1) > 0.005:
            raise ValueError('Source aspect conflicts with preservation contract.')
        q['source'] = {'path': str(p), 'sha256': s['sha256'], 'role': role, 'size': size}
    return q


def compile_prompt(q):
    mode = q['mode']
    task = {'create':'Create a new unoccupied environment layout.', 'convert':'Convert the actual attached source to a clean structural line drawing; do not redesign it.', 'repair':'Locally refine the attached verified historical-best line drawing; leave all other regions unchanged.', 'relight':'Render the actual attached structural layout as a finished colored or lit environment; preserve the shot and remove raw ink outlines for photorealistic rendering.'}[mode]
    segments = [task, 'Scene: ' + q['scene'] + '.', 'Camera and frame: ' + q['camera'] + f"; aspect {q['aspect'][0]}:{q['aspect'][1]}.",
                'Landmarks in spatial order: ' + '; '.join(q['landmarks']) + '.', 'Geometry and connections: ' + '; '.join(q['geometry']) + '.']
    if mode != 'create':
        segments.append('Lock the actual source crop, camera, object positions, visible structure, scale and occlusion. Do not infer hidden geometry except explicitly authorized reconstruction.')
    if q['preserve']:
        segments.append('Protect: ' + '; '.join(q['preserve']) + '.')
    if mode == 'repair':
        segments.append('Only repair: ' + q['repair_focus'] + '.')
    if mode == 'relight':
        segments += ['Finish: ' + q['look'] + '.', 'Apply material, color and light to the existing geometry, not new geometry. Preserve all landmarks and keep the environment empty.']
    else:
        segments.append('Select visible silhouettes and occlusion boundaries first, then physical plane breaks, supports, joins and meaningful material divisions. Suppress hidden edges, illumination boundaries, reflections, repetitive surface noise and duplicate contours.')
        if q['profile'] == 'design-detail':
            segments.append('Keep selected identity-defining ornament, functional construction seams and design details where they aid later rendering; simplify repetition with distance.')
        else:
            segments.append('Keep broad planes open; describe only structural and material-defining details, grouped by depth and focal importance.')
        segments.append('Finish as a single black-on-white layout with controlled line weights, clean joins, selective taper and white material interiors; no shaded regions, hatching for tone, gray washes, texture backgrounds or construction guides.')
    segments.append('Return one standalone scene image, edge to edge. No report, captions, collage, UI, sample grid, panels or approval marks.')
    segments.append('No people, silhouettes, mannequins or added unrelated objects' + ('; exclude ' + '; '.join(q['exclude']) if q['exclude'] else '') + '.')
    return '\n'.join(segments)


def compile_contract(path):
    p = Path(path)
    q = validate(read(p), p.parent)
    return {'schema': 1, 'case': q['case'], 'mode': q['mode'], 'aspect': q['aspect'], 'source': q['source'], 'contract_sha256': digest(p), 'prompt': compile_prompt(q), 'note': 'Local source hash proves file identity only; attach this exact source through a supported engine. The prompt alone cannot prove conditioning.'}


def verify(contract_path, output, review_path, anchor_spec=None, surface_review_path=None, *, legacy=False):
    """Verify one run. V2.1 requires the actual regional review, not a claimed pass.

    ``legacy=True`` only reproduces archived RC receipts; it cannot authorize
    a V2.1 promotion. The case gate additionally compares the original and best.
    """
    compiled = compile_contract(contract_path)
    r = read(review_path)
    out_hash = digest(output)
    w, h = image_size(output)
    source = compiled['source']
    if not isinstance(r, dict) or r.get('case') != compiled['case'] or r.get('mode') != compiled['mode'] or r.get('output_sha256') != out_hash or r.get('contract_sha256') != compiled['contract_sha256']:
        raise ValueError('Review is not bound to this exact contract and output.')
    if r.get('source_sha256') != (source['sha256'] if source else None):
        raise ValueError('Review source hash mismatch.')
    if r.get('reference_status') not in {'verified', 'unverified', 'not-applicable'}:
        raise ValueError('Explicit reference status required.')
    scalar(r.get('reference_evidence'), 'reference_evidence', 2000)
    gates = r.get('gates')
    if not isinstance(gates, dict) or set(gates) != set(GATES):
        raise ValueError('Review must contain all visual gates.')
    for k, g in gates.items():
        if not isinstance(g, dict) or g.get('status') not in STATUSES:
            raise ValueError('Invalid gate ' + k)
        scalar(g.get('evidence'), k + '.evidence', 2000)
    ratio = compiled['aspect']
    ratio_ok = abs((w / h) / (ratio[0] / ratio[1]) - 1) <= .005
    reasons = []
    if not ratio_ok:
        reasons.append('aspect-mismatch')
    if source:
        if r['reference_status'] != 'verified':
            reasons.append('reference-conditioning-unverified')
        if out_hash == source['sha256']:
            reasons.append('output-identical-to-source')
    elif r['reference_status'] != 'not-applicable':
        reasons.append('independent-source-status-mismatch')
    for key in ('deliverable', 'scene', 'occupancy', 'composition'):
        if gates[key]['status'] != 'pass':
            reasons.append(key + '-not-passed')
    anchor_result = None
    if anchor_spec is not None:
        if compiled['mode']!='convert' or not source:
            raise ValueError('Anchor line-support audit is for source conversion only, not relighting')
        from structure_anchor import audit as anchor_audit
        anchor_result=anchor_audit(source['path'],anchor_spec,output)
        if not anchor_result['pass']: reasons.append('source-structural-anchor-mismatch')
    matched = not reasons
    statuses = [g['status'] for g in gates.values()]
    regional = None
    if not legacy:
        if r.get('inspection_complete') is not True:
            reasons.append('inspection-incomplete')
            statuses.append('uncertain')
        if compiled['mode'] != 'relight':
            if surface_review_path is None:
                reasons.append('regional-finish-review-missing')
                statuses.append('uncertain')
            else:
                from surface_review import review as review_surface
                regional = review_surface(output, read(surface_review_path))
                if regional['status'] != 'pass':
                    reasons.append('regional-finish-' + regional['status'])
                    statuses.append('fail' if regional['status'] == 'fail' else 'uncertain')
    overall = 'invalid' if not matched else ('fail' if 'fail' in statuses else 'unverified' if 'uncertain' in statuses else 'provisional' if 'provisional' in statuses else 'pass')
    if digest(output) != out_hash or digest(contract_path) != compiled['contract_sha256']:
        raise ValueError('Contract or output changed during verification.')
    return {'schema': 1 if legacy else 2, 'policy_version': 'legacy' if legacy else '2.1', 'case': compiled['case'], 'mode': compiled['mode'], 'contract_sha256': compiled['contract_sha256'], 'output_sha256': out_hash, 'source_sha256': r.get('source_sha256'), 'size': [w,h], 'aspect_ok': ratio_ok, 'matched_run': matched, 'anchor_audit': anchor_result, 'surface_review': regional, 'status': overall, 'reasons': reasons, 'review': r, 'promotion_authorized': False, 'note': 'Reference conditioning, visual quality and comparisons are reviewer attestations. File, mask and receipt checks do not assess image quality. This single-run receipt never authorizes a repair promotion; use the V2.1 case gate with original and historical-best comparisons.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('compile'); c.add_argument('contract', type=Path)
    v = sub.add_parser('verify'); v.add_argument('contract', type=Path); v.add_argument('output', type=Path); v.add_argument('review', type=Path); v.add_argument('--anchor-spec', type=Path); v.add_argument('--surface-review', type=Path)
    a = p.parse_args()
    result = compile_contract(a.contract) if a.cmd == 'compile' else verify(a.contract, a.output, a.review, a.anchor_spec, a.surface_review)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if a.cmd == 'verify' and result['status'] not in ('pass', 'provisional') else 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, ImportError) as e:
        print(json.dumps({'error': str(e)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
