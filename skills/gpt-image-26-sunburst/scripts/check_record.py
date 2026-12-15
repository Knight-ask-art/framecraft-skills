#!/usr/bin/env python3
"""Deterministic acceptance gate for previously inspected image QA records."""
import json
import sys
from pathlib import Path


class InvalidRecord(ValueError):
    pass


def check(record):
    if not isinstance(record, dict):
        raise InvalidRecord('record must be an object')
    def require(condition, message):
        if not condition:
            raise InvalidRecord(message)
    def nonempty(value):
        return isinstance(value, str) and bool(value.strip())
    for key in ('case_id', 'sample_id', 'route'):
        require(nonempty(record.get(key)), f'{key} must be a nonempty string')
    for key in ('edit', 'model_verified'):
        require(type(record.get(key)) is bool, f'{key} must be a boolean')
    require(record.get('model') is None or nonempty(record.get('model')), 'model must be a string or null')
    require(not record['model_verified'] or nonempty(record.get('model')), 'verified model requires identity')
    require(record.get('baseline_id') is None or nonempty(record.get('baseline_id')), 'baseline_id must be string or null')
    criteria = record.get('criteria')
    observations = record.get('observations')
    tradeoffs = record.get('authorized_tradeoffs', [])
    require(isinstance(criteria, list) and bool(criteria), 'criteria must be a nonempty list')
    require(isinstance(observations, list), 'observations must be a list')
    require(isinstance(tradeoffs, list) and all(nonempty(x) for x in tradeoffs), 'tradeoffs must be a list of nonempty IDs')
    require(len(set(tradeoffs)) == len(tradeoffs), 'duplicate tradeoff ID')
    by_id = {}
    for c in criteria:
        require(isinstance(c, dict), 'criterion must be an object')
        cid = c.get('id')
        require(nonempty(cid) and cid not in by_id, 'criterion IDs must be unique and nonempty')
        require(nonempty(c.get('requirement')), f'{cid}: missing requirement')
        require(c.get('importance') in ('hard', 'material', 'optional'), f'{cid}: invalid importance')
        require(type(c.get('protected')) is bool, f'{cid}: protected must be boolean')
        require(not c['protected'] or c['importance'] != 'optional', f'{cid}: protected criteria cannot be optional')
        by_id[cid] = c
    if record['edit']:
        require(any(c['protected'] for c in criteria), 'edit needs protected criteria')
    for cid in tradeoffs:
        require(cid in by_id and by_id[cid]['importance'] == 'material' and not by_id[cid]['protected'], f'{cid}: invalid tradeoff')
    obs_by_id = {}
    for o in observations:
        require(isinstance(o, dict), 'observation must be an object')
        cid = o.get('id')
        require(nonempty(cid) and cid in by_id and cid not in obs_by_id, 'unknown or duplicate observation ID')
        require(o.get('status') in ('pass', 'fail', 'unknown'), f'{cid}: invalid status')
        require(nonempty(o.get('evidence')), f'{cid}: missing evidence')
        obs_by_id[cid] = o
    reject = []
    hold = []
    notes = []
    if record['edit'] and (not record.get('baseline_id') or record['baseline_id'] == record['sample_id']):
        hold.append('missing_distinct_baseline')
    if not record['model_verified']:
        notes.append('model_identity_unverified')
    for cid, c in by_id.items():
        if cid not in obs_by_id:
            if c['importance'] != 'optional':
                hold.append(f'{cid}:missing_observation')
            else:
                notes.append(f'{cid}:missing_optional_observation')
            continue
        status = obs_by_id[cid]['status']
        if status == 'pass':
            continue
        if status == 'fail' and (c['importance'] == 'hard' or c['protected']):
            reject.append(f'{cid}:failed')
        elif c['importance'] != 'optional' and cid not in tradeoffs:
            hold.append(f'{cid}:{status}')
        else:
            notes.append(f'{cid}:{status}' + (':authorized' if cid in tradeoffs else ':optional'))
    verdict = 'reject' if reject else 'hold' if hold else 'accept'
    return {'verdict': verdict, 'reject_reasons': reject, 'hold_reasons': hold, 'notes': notes,
            'model_verified': record['model_verified'], 'visual_assessment_only': True,
            'model_specific_rule_proven': False}


def main():
    if len(sys.argv) != 2:
        print('Usage: python check_record.py record.json', file=sys.stderr)
        return 3
    try:
        result = check(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({'verdict': 'invalid', 'error': str(exc)}))
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {'accept': 0, 'reject': 1, 'hold': 2}[result['verdict']]


if __name__ == '__main__':
    sys.exit(main())
