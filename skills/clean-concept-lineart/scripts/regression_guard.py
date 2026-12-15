#!/usr/bin/env python3
"""Enforce explicit, visual-review-based historical-best promotion. No image scoring."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone

DIMS = ('realism', 'fidelity', 'geometry', 'line_utility', 'neutrality')
VERDICTS = {'better', 'same', 'worse', 'uncertain'}
STATUSES = {'pass', 'provisional', 'fail', 'unverified'}
SCOPE_STATUSES = {'pass', 'fail', 'uncertain'}
MODES = {'independent', 'repair'}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def lock_case(folder):
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / '.lock'
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError('Case is locked; serialize operations and inspect stale locks manually.')
    try:
        os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def write_state(folder, state):
    fd, name = tempfile.mkstemp(dir=folder, prefix='.state-', suffix='.json')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, folder / 'state.json')
    finally:
        Path(name).unlink(missing_ok=True)


def save_image(folder, source, sha):
    suffix = source.suffix.lower()
    if suffix not in {'.png', '.jpg', '.jpeg', '.webp', '.tif', '.tiff', '.bmp'}:
        raise ValueError('Unsupported image filename extension.')
    target = folder / 'approved' / (sha + suffix)
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        if digest(target) != sha:
            raise ValueError('Existing approved snapshot is corrupt.')
    else:
        fd, name = tempfile.mkstemp(dir=target.parent, prefix='.image-')
        os.close(fd)
        try:
            shutil.copyfile(source, name)
            if digest(name) != sha:
                raise ValueError('Image changed during copy.')
            os.replace(name, target)
        finally:
            Path(name).unlink(missing_ok=True)
    return str(target.relative_to(folder))


def read_state(folder, case):
    state = json.loads((folder / 'state.json').read_text(encoding='utf-8'))
    if state.get('schema') != 2:
        raise ValueError('Legacy or unsupported state; create a new environment case, preserve old records.')
    if state.get('case') != case:
        raise ValueError('Case mismatch.')
    best = state['best']
    path = (folder / best['path']).resolve()
    if path.parent != (folder / 'approved').resolve() or not path.is_file() or digest(path) != best['sha256']:
        raise ValueError('Historical best is missing or corrupt; no promotion allowed.')
    return state


def view(folder, state):
    best = state['best']
    return {'case': state['case'], 'brief': state['brief'], 'best_sha256': best['sha256'],
            'best_status': best['status'], 'best_path': str((folder / best['path']).resolve()),
            'review_count': len(state['history'])}


def check_review(review, case, baseline_sha, candidate_sha):
    if not isinstance(review, dict):
        raise ValueError('Review must be an object.')
    for key, value in [('case', case), ('baseline_sha256', baseline_sha), ('candidate_sha256', candidate_sha)]:
        if review.get(key) != value:
            raise ValueError('Stale or mismatched review: ' + key)
    for key in ('matched_run', 'inspection_complete'):
        if type(review.get(key)) is not bool:
            raise ValueError('Review requires a boolean ' + key)
    if review.get('scope_status') not in SCOPE_STATUSES:
        raise ValueError('Review requires explicit environment scope_status.')
    if review.get('mode') not in MODES:
        raise ValueError('Review requires mode independent or repair.')
    if review['mode'] == 'repair':
        if type(review.get('conditioned_on_best')) is not bool:
            raise ValueError('Repair requires a conditioning attestation.')
        edit_sha = review.get('edit_base_sha256')
        if edit_sha is not None and (not isinstance(edit_sha, str) or not re.fullmatch(r'[0-9a-f]{64}', edit_sha)):
            raise ValueError('Invalid edit_base_sha256.')
    if review.get('absolute_status') not in STATUSES:
        raise ValueError('Invalid absolute_status.')
    if not isinstance(review.get('summary'), str) or not review['summary'].strip():
        raise ValueError('Review requires a concrete summary.')
    c = review.get('comparisons')
    if not isinstance(c, dict) or set(c) != set(DIMS):
        raise ValueError('Review must cover exactly: ' + ', '.join(DIMS))
    for key, record in c.items():
        if not isinstance(record, dict) or record.get('verdict') not in VERDICTS:
            raise ValueError('Invalid verdict: ' + key)
        if not isinstance(record.get('evidence'), str) or not record['evidence'].strip():
            raise ValueError('Missing evidence: ' + key)
    return {k: c[k]['verdict'] for k in DIMS}


def decide(state, review, candidate_sha, verdicts, actual_base_sha=None):
    reasons = []
    if candidate_sha == state['best']['sha256']:
        reasons.append('identical-to-incumbent')
    if any(x.get('decision') == 'rejected' and x.get('candidate_sha256') == candidate_sha for x in state['history']):
        reasons.append('previously-rejected-candidate')
    if review['scope_status'] != 'pass':
        reasons.append('environment-scope-' + review['scope_status'])
    if review['mode'] == 'repair':
        if not review['conditioned_on_best']:
            reasons.append('repair-conditioning-unverified')
        if actual_base_sha is None or review.get('edit_base_sha256') != state['best']['sha256'] or actual_base_sha != state['best']['sha256']:
            reasons.append('repair-base-not-historical-best')
    elif actual_base_sha is not None:
        reasons.append('independent-run-with-unexpected-base')
    if not review['matched_run']:
        reasons.append('invalid-matched-run')
    if not review['inspection_complete']:
        reasons.append('inspection-incomplete')
    if review['absolute_status'] in {'fail', 'unverified'}:
        reasons.append('absolute-gate-' + review['absolute_status'])
    if state['best']['status'] == 'pass' and review['absolute_status'] != 'pass':
        reasons.append('would-demote-passed-incumbent')
    for k, v in verdicts.items():
        if v in {'worse', 'uncertain'}:
            reasons.append(k + '-' + v)
    if 'better' not in verdicts.values():
        reasons.append('no-demonstrated-improvement')
    return reasons


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', type=Path, default=Path('./lineart-project'))
    sub = p.add_subparsers(dest='cmd', required=True)
    h = sub.add_parser('sha256')
    h.add_argument('--image', type=Path, required=True)
    for cmd in ('init', 'status', 'consider'):
        sp = sub.add_parser(cmd)
        sp.add_argument('--case', required=True)
        if cmd != 'status':
            sp.add_argument('--image', type=Path, required=True)
        if cmd == 'init':
            sp.add_argument('--brief', required=True)
            sp.add_argument('--status', choices=['provisional', 'pass'], required=True)
            sp.add_argument('--scope-status', choices=sorted(SCOPE_STATUSES), required=True)
            sp.add_argument('--inspection-complete', action='store_true')
        if cmd == 'consider':
            sp.add_argument('--review', type=Path, required=True)
            sp.add_argument('--base-image', type=Path)
    a = p.parse_args()
    if a.cmd == 'sha256':
        print(digest(a.image))
        return 0
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', a.case):
        raise ValueError('Case ID must be lowercase letters, digits and hyphens.')
    folder = a.workspace.resolve() / a.case
    with lock_case(folder):
        if a.cmd == 'init':
            if (folder / 'state.json').exists():
                raise ValueError('Case already exists; cannot replace baseline by init.')
            if a.scope_status != 'pass' or not a.inspection_complete:
                raise ValueError('Initial environment baseline requires passed scope and completed inspection.')
            if not a.brief.strip():
                raise ValueError('Locked brief is required.')
            sha = digest(a.image)
            path = save_image(folder, a.image, sha)
            state = {'schema': 2, 'case': a.case, 'brief': a.brief, 'best': {'sha256': sha, 'path': path, 'status': a.status}, 'history': []}
            write_state(folder, state)
            out = view(folder, state)
        else:
            state = read_state(folder, a.case)
            if a.cmd == 'status':
                out = view(folder, state)
            else:
                sha = digest(a.image)
                review = json.loads(a.review.read_text(encoding='utf-8'))
                verdicts = check_review(review, a.case, state['best']['sha256'], sha)
                actual_base_sha = digest(a.base_image) if a.base_image is not None else None
                reasons = decide(state, review, sha, verdicts, actual_base_sha)
                decision = 'rejected' if reasons else 'promoted'
                event = {'at': now(), 'decision': decision, 'candidate_sha256': sha,
                         'reasons': reasons, 'actual_base_sha256': actual_base_sha, 'review': review}
                if not reasons:
                    path = save_image(folder, a.image, sha)
                    state['best'] = {'sha256': sha, 'path': path, 'status': review['absolute_status']}
                state['history'].append(event)
                write_state(folder, state)
                out = {**view(folder, state), 'decision': decision, 'reasons': reasons}
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(json.dumps({'error': str(e)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
