"""Opt-in scene wording hypotheses, not an analyzer, model call, or compile receipt."""
import unicodedata

from handoff_contract import need


VERSION = 'framecraft-sunburst-scene-compensation/1'
CASES = ('warm_cast', 'two_person_sync', 'occluded_fill')


def shape(value, required, optional=()):
    need(isinstance(value, dict) and set(required) <= set(value) <= set(required) | set(optional),
         'invalid scene compensation fields; follow the documented schema')


def choice(value, *items):
    need(value in items, 'invalid scene compensation decision; choose a documented value')
    return value


def normalized(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def excerpt(value, context):
    shape(value, ('context_id', 'excerpt'))
    ident, quote = value['context_id'], value['excerpt']
    need(isinstance(ident, str) and isinstance(quote, str) and quote == quote.strip()
         and 1 <= len(quote) <= 120 and quote.isprintable(), 'invalid scene compensation excerpt')
    need(quote in context.get(ident, ''), 'scene compensation excerpt not bound to the original brief')
    return quote


def warm_cast(case, context):
    shape(case, ('intent',), ('existing_neutral',))
    intent = choice(case['intent'], 'neutral_base', 'cool_base', 'localized_warmth', 'overall_warmth', 'unknown')
    anchor = excerpt(case['existing_neutral'], context) if 'existing_neutral' in case else None
    if intent == 'unknown':
        return 'review', '保留整幅暖调，还是只保留指定光源照到的暖色？'
    if intent == 'overall_warmth':
        return 'preserved', None
    if intent == 'neutral_base':
        clause = ('Keep the specified white balance on a neutral base. Preserve existing colored light where '
                  'it actually falls; do not wash unrelated surfaces or skin with one warm tint.')
    elif intent == 'cool_base':
        clause = ('Preserve the requested cool base and keep the existing warm practical light only where '
                  'it reaches. Separate material colors from the lighting; do not warm the whole frame '
                  'or replace the brief with a uniform blue cast.')
    else:
        clause = ('Preserve the intended warm light and mood where the specified source reaches. '
                  'Keep that local color separate from the specified white balance and the underlying '
                  'material colors; do not neutralize the intended warmth or warm the whole frame.')
    if anchor:
        clause += (f' Use the existing {anchor} as the relative neutral reference where it receives neutral light;'
                   ' retain its actual lighting and do not introduce any prop.')
    return 'applied', clause


def two_person_sync(case, context):
    shape(case, ('timing',), ('people',))
    timing = choice(case['timing'], 'independent', 'deliberately_matched', 'unknown')
    people = case.get('people')
    if people is not None:
        need(isinstance(people, list) and len(people) == 2, 'two distinct existing people required')
        phrases = []
        for person in people:
            shape(person, ('role', 'beat'), ('feature',))
            feature = excerpt(person['feature'], context) if 'feature' in person else None
            phrases.append((excerpt(person['role'], context), excerpt(person['beat'], context), feature))
    if timing == 'unknown':
        return 'review', '这两人的视线和表情应同拍同步，还是应各自推进？'
    if timing == 'deliberately_matched':
        return 'preserved', None
    if people is None:
        return 'review', '请指出原简报里的两名人物和各自的可见反应，不补人、不改神态。'
    (first, first_beat, first_feature), (second, second_beat, second_feature) = phrases
    a, b = normalized(first), normalized(second)
    if a in b or b in a or normalized(first_beat) == normalized(second_beat):
        return 'review', '人物指代或反应仍然重合；在原有表演范围内，哪位看哪里、哪位先有反应？'
    clause = (f'At this same instant, {first}: {first_beat}; {second}: {second_beat}. '
              'Keep their gaze and facial reactions independently timed, within the stated performance. '
              'Do not swap facial features or blend identities; preserve any likeness specified in the brief. '
              'Do not introduce extra people or unrelated expressions.')
    for role, feature in ((first, first_feature), (second, second_feature)):
        if feature:
            clause += f' Keep {feature} with {role}.'
    return 'applied', clause


def occluded_fill(case, context):
    shape(case, ('lighting', 'eye_detail'), ('subject', 'blocker'))
    light = choice(case['lighting'], 'blocked_key_no_added_fill', 'specified_fill', 'unknown')
    eyes = choice(case['eye_detail'], 'shadow_allowed', 'clear_required', 'unknown')
    subject = excerpt(case['subject'], context) if 'subject' in case else None
    blocker = excerpt(case['blocker'], context) if 'blocker' in case else None
    if light == 'specified_fill':
        return 'preserved', None
    if light == 'unknown' or not subject or not blocker:
        return 'review', '哪一个既有遮挡物截断了哪条主光路径，且画面是否原本就有补光？'
    if eyes != 'shadow_allowed':
        return 'review', '暗侧眼睛必须清楚，还是允许保留在阴影里？若必须清楚，先核实既有光路。'
    return 'applied', (f'Where {blocker} blocks key light from reaching {subject}, keep the visible '
                       'shadow-side cheek, same-side ear and neck in the same dark value family, '
                       'with natural variations due to form and material. '
                       'Keep any existing justified ambient or reflected light, but do not add a frontal '
                       'fill or a new catchlight to brighten that eye. Do not reveal parts hidden by the occluder.')


_RULES = {
    'warm_cast': warm_cast,
    'two_person_sync': two_person_sync,
    'occluded_fill': occluded_fill,
}


def propose(packet, original, notes):
    """Run after the caller has validated the base text-only design and target."""
    shape(notes, ('version', 'handoff_id', 'cases'))
    need(notes['version'] == VERSION, 'unknown scene compensation version')
    need(notes['handoff_id'] == packet['handoff_id'], 'stale scene compensation handoff binding')
    cases = notes['cases']
    shape(cases, (), CASES)
    need(bool(cases), 'select at least one explicit scene compensation case')
    context = {item['id']: item['text'] for item in packet['task']['context']}
    decisions, clauses = {}, []
    for case in CASES:
        if case not in cases:
            continue
        decision, phrase = _RULES[case](cases[case], context)
        decisions[case] = {'status': decision}
        if decision == 'applied':
            clauses.append(phrase)
        elif decision == 'review':
            decisions[case]['question'] = phrase
    pending = any(d['status'] == 'review' for d in decisions.values())
    if pending:
        for decision in decisions.values():
            if decision['status'] == 'applied':
                decision['status'] = 'held'
    output = {
        'status': 'needs_review' if pending else 'candidate_pending_review' if clauses else 'unchanged',
        'decisions': decisions, 'semantic_review_required': True, 'covered_by_compile_receipt': False,
        'executed': False, 'visual_acceptance': False,
    }
    if clauses and not pending:
        output['candidate_text'] = original + '\n' + '\n'.join(clauses)
    return output
