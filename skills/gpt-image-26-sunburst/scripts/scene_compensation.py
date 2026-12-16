"""Opt-in scene wording hypotheses, not an analyzer, model call, or compile receipt."""
import re
import unicodedata

from handoff_contract import need


VERSION = 'framecraft-sunburst-scene-compensation/1'
OCCLUSION_LOCKS = {'light_field', 'shadow_geometry', 'value'}
SUBJECT_LOCKS = {
    'warm_cast': {'color'},
    'two_person_sync': {'expression'},
    'occluded_fill': OCCLUSION_LOCKS,
}
ENVIRONMENT_LOCKS = {
    'stage_set_layout': {'geometry', 'framing', 'camera'},
    'uniform_roughness': {'material', 'light_field', 'value'},
    'flat_cavity_fill': OCCLUSION_LOCKS,
    'cutout_depth_and_gibberish': {'camera', 'value', 'output'},
}


def shape(value, required, optional=()):
    need(isinstance(value, dict) and set(required) <= set(value) <= set(required) | set(optional),
         'invalid scene compensation fields; follow the documented schema')


def choice(value, *items):
    need(value in items, 'invalid scene compensation decision; choose a documented value')
    return value


def normalized(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def excerpt(value, context, *, unicode_space=False):
    shape(value, ('context_id', 'excerpt'))
    ident, quote = value['context_id'], value['excerpt']
    need(isinstance(ident, str) and isinstance(quote, str) and quote == quote.strip() and 1 <= len(quote) <= 120
         and all(c.isprintable() or unicode_space and unicodedata.category(c) == 'Zs' for c in quote),
         'invalid scene compensation excerpt')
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


def cited_only_under_peer(binding, context, peer, own):
    """Only a direct, signed row is evidence here; never guess from prose or ID order."""
    quote = binding['excerpt']
    lines = [line for line in context[binding['context_id']].splitlines() if quote in line]
    for line in lines:
        row = re.fullmatch(r'([^:：]+)[:：](.*)', line)
        if not row or normalized(row[1]) != peer or quote not in row[2]:
            return False
        # Two cards on one line are not an unambiguous peer row.
        if re.search(re.escape(own) + r'\s*:', normalized(row[2])):
            return False
    return bool(lines)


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
    for person, peer, own in ((people[0], b, a), (people[1], a, b)):
        for field in ('beat', 'feature'):
            if field in person and cited_only_under_peer(person[field], context, peer, own):
                return 'review', '该动作或特征只摘自另一位角色的署名行。请核对原稿，确认各自的归属。'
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


def declared_environment_share(source, evidence, visibility):
    # Whitespace and width variants are normal; a number from a bound, range or
    # unrelated label is not an exact area. Read the complete context item.
    source = unicodedata.normalize('NFKC', source).casefold()
    quantity = str(visibility) + r'\s*%'
    if source.count('%') != 1 or not re.search(r'(?<![\d.])' + quantity, evidence):
        return False
    chinese = (r'占(?:据|了)?\s*(?:(?:整[个幅张]|全幅)\s*)?(?:画面|构图|镜头)'
               r'(?:的|比例(?:为|是|[:=])?)?\s*' + quantity)
    english = (r'\b(?:occupies|fills|makes up|accounts for|takes up|covers)\s+' + quantity +
               r'\s+of\s+(?:the|this)\s+(?:image|frame|shot|composition)')
    exact = re.search(r'(?:^|[。.!?;\n])([^。.!?;\n]*?)(?:' + chinese + '|' + english +
                      r')\s*(?=$|[。.!?;\n])', source)
    not_a_location_share = (r'(?:不|未|没(?:有)?|\bnot)\s*$'
                            r'|(?:人物|人脸|商品|标签|主体|\b(?:person|face|product|label|subject)\b)\s*$')
    return bool(exact and not re.search(not_a_location_share, exact[1]))


def visible_environment(notes, packet, context):
    """Check an author's source-bound declaration, never estimate pixels or infer from a place name."""
    if 'environment' not in notes:
        return False
    env = notes['environment']
    shape(env, ('view', 'visibility'), ('evidence',))
    view = choice(env['view'], 'location', 'controlled_studio', 'fully_blurred', 'prop_only',
                  'portrait_only', 'unknown')
    visibility = env['visibility']
    need(visibility in ('verified', 'unknown') or type(visibility) is int and 0 <= visibility <= 100,
         'visibility must be verified, unknown, or the declared whole percentage')
    evidence = normalized(excerpt(env['evidence'], context, unicode_space=True)) if 'evidence' in env else ''
    if not evidence or view != 'location' or packet['task']['medium'] != 'photo' or visibility == 'unknown':
        return False
    source = context[env['evidence']['context_id']]
    if visibility == 'verified':
        # Do not let a shorter quote conceal a percentage elsewhere in this item.
        return not re.search(r'%|百分之|\bpercent(?:age)?\b', normalized(source))
    need(declared_environment_share(source, evidence, visibility),
         'visibility must match an exact, unqualified frame percentage in the cited context item')
    return visibility > 30


def stage_set_layout(case, context):
    shape(case, ('layout',), ('route', 'foreground_crop'))
    layout = choice(case['layout'], 'working_path', 'intentional_symmetry', 'locked', 'unknown')
    route = excerpt(case['route'], context) if 'route' in case else None
    crop = excerpt(case['foreground_crop'], context) if 'foreground_crop' in case else None
    if layout in ('intentional_symmetry', 'locked'):
        return 'preserved', None
    if layout == 'unknown' or not route:
        return 'review', '哪条实际通行线或靠墙使用关系可以落实，构图是否刻意对称？'
    clause = (f'Follow the existing path of use: {route}. Leave that passage open; '
              'avoid a staged semicircle or mirrored framing.')
    if crop:
        clause += f' Keep only the specified foreground cut at the frame edge: {crop}.'
    return 'applied', clause


def uniform_roughness(case, context):
    shape(case, ('surfaces',))
    surfaces = case['surfaces']
    need(isinstance(surfaces, list) and len(surfaces) in (2, 3), 'cite two or three adjacent visible surfaces')
    responses = {'narrow': 'narrow reflection with a defined edge',
                 'soft': 'soft sheen with a feathered edge', 'matte': 'matte, diffuse transition'}
    pairs = []
    for item in surfaces:
        shape(item, ('surface', 'reflection'))
        pairs.append((excerpt(item['surface'], context), choice(item['reflection'], *responses, 'unknown')))
    names = [normalized(name) for name, _ in pairs]
    kinds = {kind for _, kind in pairs}
    if ('unknown' in kinds or len(kinds) < 2 or
            any(a in b for i, a in enumerate(names) for j, b in enumerate(names) if i != j)):
        return 'review', '哪些相邻可见表面在同一光源下确有不同反光？同种表面不强拉差异。'
    return 'applied', ('In the same incident light, keep the existing finishes distinct: ' +
                       '; '.join(f'{name}: {responses[kind]}' for name, kind in pairs) + '.')


def flat_cavity_fill(case, context):
    shape(case, ('lighting',), ('cavity', 'wear'))
    lighting = choice(case['lighting'], 'blocked', 'specified_fill', 'unknown')
    cavity = excerpt(case['cavity'], context) if 'cavity' in case else None
    wear = ''
    if 'wear' in case:
        trace = case['wear']
        shape(trace, ('cause', 'site'))
        cause = choice(trace['cause'], 'traffic', 'moisture')
        site = excerpt(trace['site'], context)
        wear = f' Keep the stated {cause} marks local to {site}, without scattered speckles.'
    if lighting == 'specified_fill':
        return 'preserved', None
    if lighting == 'unknown' or not cavity:
        return 'review', '哪片现有遮挡挡住了入射光？先核对暗处的实际补光与反射。'
    return 'applied', (f'At the existing occlusion ({cavity}), keep only the blocked area darker than '
                       'adjacent lit surfaces. Retain real bounce and shadow detail; no added fill.' + wear)


def cutout_depth_and_gibberish(case, context):
    shape(case, ('depth',), ('planes', 'distant_text'))
    depth = choice(case['depth'], 'progressive', 'locked', 'unknown')
    planes = excerpt(case['planes'], context) if 'planes' in case else None
    lettering = ''
    if 'distant_text' in case:
        text = case['distant_text']
        shape(text, ('legibility', 'target'))
        target = excerpt(text['target'], context)
        legibility = choice(text['legibility'], 'not_readable', 'required', 'unknown')
        if legibility == 'required' or depth == 'locked':
            return 'preserved', None
        if legibility == 'unknown':
            return 'review', '远处哪些字必须逐字读清？未指明不可读的文字不简化。'
        lettering = f' Only {target} reads as distant color and shape, without simulated letters.'
    if depth == 'locked':
        return 'preserved', None
    if depth == 'unknown' or not planes:
        return 'review', '哪段近远层次允许变化？先保住清晰度与原字。'
    return 'applied', (f'Across {planes}, let sharpness and contrast through the air fall off gradually with distance, '
                       'not at a hard cutout edge. Keep all required lettering exact and legible.' + lettering)


_RULES = {
    'warm_cast': warm_cast,
    'two_person_sync': two_person_sync,
    'occluded_fill': occluded_fill,
    'stage_set_layout': stage_set_layout,
    'uniform_roughness': uniform_roughness,
    'flat_cavity_fill': flat_cavity_fill,
    'cutout_depth_and_gibberish': cutout_depth_and_gibberish,
}
CASES = tuple(_RULES)


def propose(packet, original, notes):
    """Run after the caller has validated the base text-only design and target."""
    shape(notes, ('version', 'handoff_id', 'cases'), ('environment',))
    need(notes['version'] == VERSION, 'unknown scene compensation version')
    need(notes['handoff_id'] == packet['handoff_id'], 'stale scene compensation handoff binding')
    cases = notes['cases']
    shape(cases, (), CASES)
    need(bool(cases), 'select at least one explicit scene compensation case')
    context = {item['id']: item['text'] for item in packet['task']['context']}
    selected = ENVIRONMENT_LOCKS.keys() & cases.keys()
    need(len(selected) <= 2, 'choose at most two relevant environment cases')
    need(selected or 'environment' not in notes, 'environment notes require an environment case')
    visible = visible_environment(notes, packet, context)
    protected = {lock['target'] for lock in packet['scope']['protected']}
    decisions, clauses = {}, []
    for case in CASES:
        if case not in cases:
            continue
        decision, phrase = _RULES[case](cases[case], context)
        if case in selected:
            preserve = not visible or not protected.isdisjoint(ENVIRONMENT_LOCKS[case])
        else:
            # Suppress only new wording: unresolved subject evidence still holds the entire candidate.
            preserve = decision == 'applied' and not protected.isdisjoint(SUBJECT_LOCKS[case])
        if preserve:
            decision, phrase = 'preserved', None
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
        if any(decisions[key]['status'] == 'applied' for key in selected):
            clauses[-1] += (' Preserve the specified framing, white balance, identities and required text.'
                            ' Add no subjects, props or lettering.')
        output['candidate_text'] = original + '\n' + '\n'.join(clauses)
    return output
