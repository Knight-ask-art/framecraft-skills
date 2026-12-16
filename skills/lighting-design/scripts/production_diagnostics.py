"""Route a production symptom to a bounded, read-only review checklist."""
import re

from scene_constraints import fold, query_parts

SCOPES = ('inspect', 'capture', 'grade', 'output', 'art')
# Only an explicitly selected scope and allowed dimension can expose a change.
SCOPE_CHANGES = {
    'capture': {'camera', 'framing', 'light_field', 'shadow_geometry'},
    'grade': {'value', 'color'},
    'output': {'output'},
    'art': {'color', 'value'},
}
TEXT_LIMIT = re.compile(r'别(?:改|动|加|用|换)|不(?:改|动|调整|改变)|不能|不可|不得|禁止|严禁|保持原|保持不变|锁定|\b(?:do not|don.t|must not|keep original|keep existing)\b')
NEGATIVE_LOCKS = {
    '改快门': {'camera'}, '动相机': {'camera'}, '重照明': {'light_field', 'shadow_geometry'},
    '改构图': {'framing'}, '改变构图': {'framing'}, '改固有色': {'intrinsic_color'},
    'relight': {'light_field', 'shadow_geometry'}, 'move the camera': {'camera', 'framing'},
}
TEXT_SCOPE = {
    'grade': re.compile(r'只(?:能|许)?(?:调色|修色)|仅(?:允许)?(?:调色|修色)|\b(?:grade|colour correct|color correct) only\b'),
    'inspect': re.compile(r'只(?:是|能|许)?(?:检查|分析|看(?:一下)?|观察)|仅(?:检查|分析|观察)|\b(?:inspect|analyze|analyse) only\b'),
    'output': re.compile(r'仅(?:改)?导出|只(?:改)?导出|\b(?:export|output) only\b'),
}
FIELDS = {'id', 'name', 'aliases', 'signals', 'media', 'scope', 'changes', 'checks', 'related',
          'sources', 'decision', 'change', 'fallback', 'acceptance', 'preserve'}


def validate(cards, catalog, media, lock_labels):
    if not isinstance(cards, dict) or set(cards) != {'version', 'sources', 'workflows'} or cards['version'] != 1:
        raise ValueError('E_PRODUCTION_CATALOG')
    sources, workflows = cards['sources'], cards['workflows']
    if not isinstance(sources, dict) or not isinstance(workflows, list) or not workflows:
        raise ValueError('E_PRODUCTION_CATALOG')
    for sid, source in sources.items():
        if (set(source) != {'url', 'scope'} or not source['url'].startswith('https://')
                or not source['scope'].strip()):
            raise ValueError('E_PRODUCTION_SOURCE: ' + sid)
    seen = set()
    for row in workflows:
        if set(row) != FIELDS or row['id'] in seen:
            raise ValueError('E_PRODUCTION_WORKFLOW')
        seen.add(row['id'])
        if (row['scope'] not in SCOPE_CHANGES or not row['changes']
                or not set(row['changes']) <= SCOPE_CHANGES[row['scope']]
                or not row['media'] or not set(row['media']) <= media
                or not set(row['preserve']) <= set(lock_labels)
                or set(row['changes']) & set(row['preserve'])):
            raise ValueError('E_PRODUCTION_SCOPE: ' + row['id'])
        if (not row['aliases'] or not all(x.strip() and len(x) > 1 for x in row['aliases'])
                or len(row['signals']) < 2 or not all(
                    group and all(isinstance(term, str) and len(term.strip()) > 1 for term in group)
                    for group in row['signals'])
                or not row['checks'] or not all(x.strip() for x in row['checks'].values())
                or not row['related'] or not set(row['related']) <= set(catalog['entries'])
                or not row['sources'] or not set(row['sources']) <= set(sources)
                or not all(row[k].strip() for k in ('name', 'decision', 'change', 'fallback', 'acceptance'))):
            raise ValueError('E_PRODUCTION_KNOWLEDGE: ' + row['id'])
    return set().union(*(row['checks'] for row in workflows))


def has(text, term):
    term = fold(term)
    if not term.isascii():
        return term in text
    # Respect Latin token boundaries but permit conventional mixed script such
    # as “相机的S-Log3和Log C4”, rather than treating CJK as part of the Latin ID.
    return re.search(r'(?<![a-z0-9_-])' + re.escape(term) + r'(?![a-z0-9_-])', text) is not None


def matches_workflow(text, workflow):
    if any(has(text, name) for name in (workflow['id'], *workflow['aliases'])):
        return True
    # An ordinary description may name a source and symptom (or two delivery
    # targets and an intended operation) with other text between them.
    return all(any(has(text, term) for term in group) for group in workflow['signals'])


def diagnose(query, cards, *, medium=None, scope='inspect', evidence=(), hold=(), allow=(), protect=()):
    q, negative = query_parts(query)
    folded = fold(query)
    negative_locks = set().union(*(NEGATIVE_LOCKS.get(part, set()) for part in negative))
    text_limit = bool(any(part not in NEGATIVE_LOCKS for part in negative) or TEXT_LIMIT.search(folded))
    text_scope_conflict = any(rule.search(folded) and requested != scope
                              for requested, rule in TEXT_SCOPE.items())
    candidates = []
    for row in cards['workflows']:
        if matches_workflow(q, row) and not any(matches_workflow(neg, row) for neg in negative):
            candidates.append(row)
    matches = [r for r in candidates if medium is None or medium in r['media']]
    result = {
        'status': 'no_candidate',
        'candidates': [{'id': r['id'], 'name': r['name'], 'scope': r['scope']} for r in matches],
        'context_excluded': [r['id'] for r in candidates if r not in matches],
        'negative_phrases': negative,
        'scope': scope,
        'proposed_change': None,
        'executed': False,
        'visual_validation': 'not_performed',
        'evidence_note': 'Evidence labels are caller declarations, not verified media. Review the actual shots and authorization.',
    }
    if len(matches) > 1:
        result.update(status='needs_context', reason='Separate the symptoms or identify the actual medium before choosing a checklist.')
    if len(matches) != 1:
        return result

    row = matches[0]
    missing = {k: v for k, v in row['checks'].items() if k not in evidence and k not in hold}
    held = {k: v for k, v in row['checks'].items() if k in hold}
    preserve = set(row['preserve']) | set(protect) | negative_locks
    blocked = sorted(set(row['changes']) & preserve)
    unauthorized = sorted(set(row['changes']) - set(allow))
    result.update(
        workflow=row['id'], checks=row['checks'], missing_evidence=missing, held_evidence=held,
        protected=sorted(preserve), blocked_changes=blocked,
        unauthorized_changes=unauthorized, decision=row['decision'],
        fallback=row['fallback'], acceptance=row['acceptance'], related=row['related'],
        sources=[cards['sources'][sid] for sid in row['sources']],
    )
    if scope == 'inspect':
        result.update(status='needs_evidence' if missing or held else 'review_only',
                      reason='Inspection never suggests changing the scene or file.')
    elif scope != row['scope'] or blocked or unauthorized or text_limit or text_scope_conflict:
        # Unresolved negative instructions can contain limits not represented by flags.
        # Never funnel them into an affirmative change or strip them on the user's behalf.
        result.update(status='blocked_scope',
                      reason='Wrong scope, missing permission, protected dimensions, or unresolved negative instructions.')
    elif not medium or missing or held:
        result.update(status='needs_evidence', reason='Confirm the actual medium and resolve missing or adverse checkpoint evidence.')
    else:
        result.update(status='candidate_checklist', proposed_change=row['change'],
                      reason='Conditional guidance only, not permission to execute or evidence of improvement.')
    return result
