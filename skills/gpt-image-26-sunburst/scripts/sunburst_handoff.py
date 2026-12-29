#!/usr/bin/env python3
"""Draft a Sunburst scene from a sealed, text-only generation handoff. Never submits."""
import argparse
import json
import sys
from pathlib import Path

import handoff_contract as contract
import scene_compensation as compensation

COMPILER = 'gpt-image-26-sunburst'
MODEL = 'gpt-image-2.6-sunburst'


def draft(packet, offer=None):
    """Preserve literal clauses. A checked declaration is not evidence of execution."""
    contract.validate_handoff(packet)
    task = packet['task']
    need = contract.need
    need(task['operation'] == task['logical_path'] == 'generate', 'text generation only; review the requested operation')
    need(not packet['references'], 'reference binding needs a separate input review')
    need(not packet.get('extensions', {}).keys() - {'lighting-design.causal-relations'},
         'comparison or unhandled extension: review separately')
    need(task['context'] and task['medium'].strip(), 'scene context and medium required')
    need(packet.get('appearance_context', {}).get('color', {}).get('precision', 'descriptive') == 'descriptive',
         'numeric color requires a separate review')
    parts = ['Medium: ' + task['medium']]
    mappings = []

    def add(identifier, phrase, *, soft=False, native=False):
        need(phrase.strip(), 'blank text for ' + identifier)
        parts.append(('Prefer: ' if soft else '') + phrase)
        mappings.append({
            'id': identifier, 'excerpt': phrase, 'method': 'text', 'reference_ids': [],
            'support': 'native' if native else 'translated', 'disposition': 'mapped',
            'note': 'Text mapping only; check visible meaning separately.',
        })

    for item in task['context']:
        add(item['id'], item['text'])
    for rule in packet['relations']:
        need('region_binding' not in rule and set(rule['requires']) <= {'text'},
             'non-text capability required: ' + rule['id'])
        add(rule['id'], rule['fallback_text'], soft=rule['strength'] == 'preferred',
            native=offer is not None and 'text' in rule['requires'])
    for lock in packet['scope']['protected']:
        add('lock:' + lock['target'], 'Preserve ' + lock['target'].replace('_', ' ') + '.')
    text = '\n'.join(parts)
    # Keep the same control markers out of drafts as the shared scene-only check.
    need(not any(marker in text for marker in (
        contract.PROTOCOL, contract.RECORD, '"handoff_id":', '"record_id":',
        'proposal_sha256', 'catalog_sha256', 'graph_sha256',
        'lighting-design.causal-relations', 'lighting-design.comparison',
    )), 'control metadata in scene text')
    result = {
        'status': 'draft_only', 'text': text, 'handoff_id': packet['handoff_id'],
        'coverage': {m['id']: m['excerpt'] for m in mappings},
        'semantic_review_required': True, 'executed': False, 'visual_acceptance': False,
    }
    if offer is None:
        return result
    contract.validate_record(packet, offer, 'capability', COMPILER)
    need(offer['model'] == MODEL and offer['capabilities']['text'] is True,
         'matching Sunburst text capability required')
    receipt = contract.seal({
        'protocol': contract.RECORD, 'kind': 'compile', 'handoff_id': packet['handoff_id'],
        'compiler_id': COMPILER, 'capability_id': offer['record_id'], 'status': 'compiled',
        'declared_changes': [], 'references': [], 'mappings': mappings,
        'compiled_text_digest': contract.sha(text.encode('utf-8')),
        'semantic_review': {'status': 'pending', 'reviewer': None, 'note': 'Compare with the original brief.'},
        'note': 'Offline text compilation, not an execution request.',
    }, 'record_id')
    result['checks'] = contract.check_compile(packet, offer, receipt, text=text)
    result['receipt'] = receipt
    result['status'] = 'compiled_pending_review'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('handoff', type=Path, help='sealed light-color-handoff/2.0 JSON')
    parser.add_argument('--capability', type=Path, help='optional matching capability declaration for a pending receipt')
    parser.add_argument('--scene-compensation', type=Path,
                        help='optional, brief-bound scene compensation notes; returns a separate review draft')
    args = parser.parse_args()
    try:
        packet = contract.read(args.handoff)
        result = draft(packet, contract.read(args.capability) if args.capability else None)
        if args.scene_compensation:
            result['scene_compensation'] = compensation.propose(
                packet, result['text'], contract.read(args.scene_compensation))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'status': 'blocked', 'reason': str(exc), 'executed': False}))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    raise SystemExit(main())
