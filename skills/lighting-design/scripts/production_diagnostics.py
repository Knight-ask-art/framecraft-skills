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
# Parse the entire coordinated lock before removing any symptom words.
# Keeping exposure is not a backlit-window symptom. An adjective or a
# reversed list (“保留现有颜色和曝光”) must not silently drop either lock.
_COLOR = r'颜色|色彩|色调'
_FIELD = rf'(?:(?:当前|现有|已有|既有|原有|原来|原始|原|拍摄)的?)?(?:曝光(?:量|值)?|{_COLOR})'
_PAIR = rf'{_FIELD}(?:\s*(?:和|与|及|以及|、|跟)\s*{_FIELD})?'
_EN_FIELD = r'(?:(?:the|existing|current|original) )*(?:exposure|colou?rs?)'
_EN_PAIR = rf'{_EN_FIELD}(?: and {_EN_FIELD})?'
RETAIN = re.compile(
    rf'(?:保持|保留|维持|锁定|锁住|固定|不改|不动|别动|别改|不调整|不改变)\s*{_PAIR}(?:不变)?'
    rf'|{_PAIR}\s*(?:保持不变|锁定|锁住|固定|不变|不动|不改|照旧)'
    rf'|\b(?:(?:keep|lock|preserve|retain) {_EN_PAIR}(?: unchanged)?|{_EN_PAIR} (?:locked|unchanged))\b'
)
# An isolated, understood lock need not block an unrelated permitted change.
# An unresolved compound (e.g. 不改曝光和其他东西) still hits TEXT_LIMIT.
RETAIN_CLAUSE = re.compile(r'(^|[.,;!?。\n])\s*(?:' + RETAIN.pattern + r')\s*(?=$|[.,;!?。\n])')
COLOR_LOCK = re.compile(r'(?:不|别|不许|不准)(?:调色|修色|改色)')
# The moiré card uniquely requires changing both framing and camera to try
# angles or distances. Don't impose its capture locks on other workflows.
_FRAMING = r'取景|构图|裁切|机位|相机位置'
_EN_FRAMING = r'framing|composition|crop|camera position'
_SHOT_FIELD = rf'(?:(?:现有|原有|原来|原始|原)的?)?(?:{_FRAMING}|相机)'
_SHOT_PAIR = rf'{_SHOT_FIELD}(?:\s*(?:和|与|以及|及|、|跟)\s*{_SHOT_FIELD})?'
_EN_SHOT_FIELD = rf'(?:(?:the|existing|current|original) )*(?:{_EN_FRAMING}|camera)'
_EN_SHOT_PAIR = rf'{_EN_SHOT_FIELD}(?: and {_EN_SHOT_FIELD})?'
_MOVE_LOCK = r'(?:不能|不许|不准|不要|不|别)(?:调整|改变|改动|移动|改|动|挪)'
MOIRE_LOCK = re.compile(
    rf'(?:保持|保留|维持|锁定|锁住|(?<!不)(?<!没)(?<!无需)(?<!不用)(?<!不必)(?<!不要)固定'
    rf'|{_MOVE_LOCK})\s*{_SHOT_PAIR}'
    rf'|{_SHOT_PAIR}\s*(?:都|均)?(?:已经|已)?(?:保持不变|锁定|锁住|固定|不变|照旧|{_MOVE_LOCK})'
    rf'|\b(?:(?:keep|lock|preserve|retain|(?<!not )fixed|locked) {_EN_SHOT_PAIR}(?: unchanged)?'
    rf'|{_EN_SHOT_PAIR} (?:(?:is|are) )?(?:fixed|locked|unchanged))\b'
)
MOIRE_INSPECT = re.compile(r'(?:只|仅)(?:能|许|准|允许)?(?:诊断|检查|分析|查看|看|观察|验证|核对)(?!到|见|过|了)')
# Only normalize the interrogative in this diagnostic. Keep real negatives,
# including 没有串色, and leave the general knowledge search untouched.
SPILL_QUESTION = re.compile(r'有没有(?=(?:明显的?|出现|发生)?(?:串色|染色|溢色|溢光|越界|偏色|色偏))')
# Require a source and a relevant region together. A black monitor preview,
# a crushed background or simply a low-key look says nothing about skin detail.
_SKIN_REGION = r'(?:左|右)?(?:脸颊|面颊|脸部|面部|眼窝|耳颈|暗侧脸颊)'
_SHADOW = r'(?:暗部|阴影|暗侧)'
SOURCE_SHADOW_LOSS = re.compile(
    r'(?:^|[,;:.!?。\n])\s*(?:已确认|确认|核对发现)?在?(?:这张|这段)?'
    r'(?:原片|源片|原始素材|源素材)(?:中|里|上)?的?'
    rf'(?:{_SKIN_REGION}(?:的?{_SHADOW})?|{_SHADOW})'
    r'(?:的?(?:细节|层次|纹理))?(?:已经|已)?(?:完全|彻底|全部|全|都)?'
    r'(?:丢(?:失|了|光|尽|(?=$|[,;.!?。\n]))|没了|压死|(?:剪切|压)[成至](?:一片)?(?:纯黑|死黑)'
    r'|一片死黑|无(?:任何)?(?:细节|层次))'
)
NEGATIVE_LOCKS = {
    '改曝光': {'camera', 'value'}, '动曝光': {'camera', 'value'},
    '改快门': {'camera'}, '动相机': {'camera'}, '重照明': {'light_field', 'shadow_geometry'},
    '改构图': {'framing'}, '改变构图': {'framing'}, '改固有色': {'intrinsic_color'},
    'relight': {'light_field', 'shadow_geometry'}, 'move the camera': {'camera', 'framing'},
}
TEXT_SCOPE = {
    'capture': re.compile(r'只(?:能|许)?(?:改|调)相机|仅(?:允许)?(?:改|调)相机|\b(?:capture|camera) only\b'),
    'grade': re.compile(r'只(?:能|许)?(?:调色|修色)|仅(?:允许)?(?:调色|修色)|\b(?:grade|colour correct|color correct) only\b'),
    # “只看到/只看到了” reports an observation, not a restriction.
    'inspect': re.compile(r'只(?:是|能|许|想)?(?:请你)?(?:检查|分析|看(?!到|见|过|了)|观察)|仅(?:检查|分析|观察)|\b(?:inspect|analyze|analyse) only\b'),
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
    if term == '日光':  # 日光灯 is a fluorescent lamp, not evidence of daylight.
        return re.search(r'日光(?!灯|色|型)', text) is not None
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
    q, negative = query_parts(SPILL_QUESTION.sub('是否有', query))
    folded = fold(query)
    negative_locks = set().union(*(NEGATIVE_LOCKS.get(part, set()) for part in negative))
    for lock in RETAIN.finditer(folded):
        phrase = lock.group()
        if '曝光' in phrase or 'exposure' in phrase:
            negative_locks.update(('camera', 'value'))
        if re.search(rf'{_COLOR}|colou?r', phrase):
            negative_locks.add('color')
    q = RETAIN.sub(' ', q)
    if COLOR_LOCK.search(folded):
        negative_locks.add('color')
    text_limit = bool(any(part not in NEGATIVE_LOCKS for part in negative)
                      or TEXT_LIMIT.search(RETAIN_CLAUSE.sub(' ', folded)))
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
    is_moire = row['id'] == 'pattern-moire'
    if is_moire:
        for lock in MOIRE_LOCK.finditer(folded):
            phrase = lock.group()
            if re.search(rf'{_FRAMING}|{_EN_FRAMING}', phrase):
                negative_locks.add('framing')
            if re.search(r'相机(?!位置)|camera(?! position)', phrase):
                negative_locks.add('camera')
        if scope != 'inspect' and MOIRE_INSPECT.search(folded):
            text_scope_conflict = True
    preserve = set(row['preserve']) | set(protect) | negative_locks
    blocked = sorted(set(row['changes']) & preserve)
    unauthorized = sorted(set(row['changes']) - set(allow))
    permitted = scope == row['scope'] and not (blocked or unauthorized or text_limit or text_scope_conflict)
    checks = row['checks']
    if is_moire and not permitted:
        # Keep the checkpoint (and any missing/held state), not a request for a new take.
        checks = {**checks, 'angle-distance-test': '保持机位、裁切和光场，只查已有的角度或距离对照；没有则待核。'}
    if row['id'] == 'lowkey-skin' and SOURCE_SHADOW_LOSS.search(folded):
        # A user-reported loss takes precedence over a stale checkpoint label.
        # Keep the other holds and the ordinary scope/permission checks intact.
        hold = {*hold, 'local-detail'}
        checks = {**checks, 'local-detail': '原话提到暗部丢失，先核对原片与监看链。未确认目标区域仍有层次前，不建议提亮或补纹理。'}
    missing = {k: v for k, v in checks.items() if k not in evidence and k not in hold}
    held = {k: v for k, v in checks.items() if k in hold}
    result.update(
        workflow=row['id'], checks=checks, missing_evidence=missing, held_evidence=held,
        protected=sorted(preserve), blocked_changes=blocked,
        unauthorized_changes=unauthorized, decision=row['decision'],
        fallback=row['fallback'], acceptance=row['acceptance'], related=row['related'],
        sources=[cards['sources'][sid] for sid in row['sources']],
    )
    if scope == 'inspect':
        result.update(status='needs_evidence' if missing or held else 'review_only',
                      reason='Inspection never suggests changing the scene or file.')
    elif not permitted:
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
