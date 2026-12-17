"""Conservative scene consistency checks. Authored scene labels, not pixel recognition.
No inference of material or light identity from a selected knowledge entry alone.
"""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import re, unicodedata

DAY={'clear-sun','overcast-sky','low-sun','twilight-sky','open-shade','moonlit-field','cloud-break'}
ARTIFICIAL={'tungsten-source','candle-source','led-source','fluorescent-source','discharge-sign','projected-pattern'}
# Direct sun and sky are distinct components. Split them into source IDs when both exist.
IDENTITIES=DAY|ARTIFICIAL
QUALITY={'large-soft-source':'soft','small-hard-source':'hard'}
ROLE_ATTRIBUTES={'lighting':{'light_field','value','color','medium_structure'},'tone':{'value','color'},'material':{'material_response','value','color'},'style':{'value','color','imaging_effect'},'source':{'light_field','value','color','material_response','medium_structure','imaging_effect'}}

def fold(s):return unicodedata.normalize('NFKC',s).casefold()
def has(text,word):
    word=fold(word);return bool(re.search(r'(?<![\w-])'+re.escape(word)+r'(?![\w-])',text)) if word.isascii() else word in text

def light_issues(lights,bindings,entries):
    per={k:set() for k,l in lights.items() if l.get('source_identity')};quality_by_receiver={}
    for b in bindings:
        if b['use']=='review' or b['evidence'] not in ('designed','observed') or entries[b['entry']]['domain']!='light':continue
        k=b['entry'].rsplit('.',1)[-1]
        for source in b['sources']:
            per.setdefault(source,set()).add(k)
            if k in QUALITY:
                for r in b['regions']:quality_by_receiver.setdefault((source,r),set()).add(k)
    errors=['E_SOURCE_QUALITY_CONFLICT: '+sid+' '+r for (sid,r),qs in quality_by_receiver.items() if len(qs)>1]
    for sid,ks in per.items():
        l=lights[sid];desc=fold(' '.join([l['position'],l['quality'],l['strength']]))
        identities=ks&IDENTITIES
        declared=l.get('source_identity')
        if declared:identities=identities|{declared.rsplit('.',1)[-1]}
        if len(identities)>1:
            # 'low sun' can refine a direct sun, not substitute a sky or artificial emitter.
            if identities!={'clear-sun','low-sun'}:errors.append('E_SOURCE_IDENTITY_CONFLICT: '+sid+' '+','.join(sorted(identities)))
        if l['evidence'] not in ('designed','observed'):continue
        qual=fold(l['quality']+' '+l['strength']);soft=any(has(qual,x) for x in ('soft','diffuse','diffused','broad diffuse','柔光','漫射'))
        hard=any(has(qual,x) for x in ('hard','hard-edged','small hard source','硬光'))
        if soft and not hard and 'small-hard-source' in ks or hard and not soft and 'large-soft-source' in ks:errors.append('E_BASE_SOURCE_QUALITY: '+sid)
        daylight=any(has(desc,x) for x in ('daylight','sunlight','sky','north window','天光','日光','太阳'))
        named_lamp=any(has(desc,x) for x in ('tungsten','candle','led','fluorescent','neon','钨丝灯','蜡烛','荧光灯','霓虹'))
        if daylight and not named_lamp and identities&ARTIFICIAL or named_lamp and not daylight and identities&DAY:errors.append('E_BASE_SOURCE_IDENTITY: '+sid)
        if soft and not hard and identities&{'clear-sun','low-sun'} and has(desc,'diffuse'):errors.append('E_BASE_SOURCE_DIRECTNESS: '+sid)
        if l['kind']=='indirect' and identities:errors.append('E_INDIRECT_NOT_EMITTER: '+sid)
        lamp_tokens={'tungsten-source':'tungsten','candle-source':'candle','led-source':'led','fluorescent-source':'fluorescent','discharge-sign':'neon'}
        named={k for k,w in lamp_tokens.items() if has(desc,w)}
        if named and identities&ARTIFICIAL and not identities<=named:errors.append('E_BASE_EMITTER_TYPE: '+sid)
    return errors

# Conservative authored-label resolver. Ambiguous or unknown identity is not confirmed.
def material_match(region,entry,entries,mat,strict=False):
    known=region.get('material_id')
    def base(k):return mat(entries[k],'variant_of') or k
    def compatible(k):
        return k==entry['id'] or (base(k)==base(entry['id']) and (entries[k]['kind']=='identity' or entry['kind']=='identity'))
    text=fold(region['semantic']); found=[]
    for k,e in entries.items():
        if e['domain']!='material' or e['kind'] not in ('identity','variant'):continue
        for a in e['aliases']:
            if len(a)>=2 and has(text,a):found.append((len(a),k))
    # A specific full name outranks its generic substrate alias, not a different named material.
    candidates={k for n,k in found if not any(n2>n and base(k)==base(k2) for n2,k2 in found)}
    # A ceramic/porcelain body and paper reserve may be described generically in the scene.
    generic={'ceramic':'ceramic','陶瓷':'ceramic','paper':'paper','纸':'paper','face':'biological','facial skin':'biological','skin':'biological'}
    families={family for label,family in generic.items() if has(text,label)}
    if known:
        if known not in entries or entries[known]['kind'] not in ('identity','variant'):return False,'unknown authored material_id'
        if candidates and not any(base(x)==base(known) and (x==known or entries[x]['kind']=='identity' or entries[known]['kind']=='identity') for x in candidates):
            # Ink/watercolor can depict water on reserved paper; explicit support-layer identity is different from depicted material.
            if not (not strict and mat(entries[known],'material_family')=='paper' and 'paper' in families and any(has(text,t) for t in ('empty paper','blank paper','paper reserve','留白'))):return False,'authored material_id contradicts named region'
        if not compatible(known):return False,'material_id does not match selected material'
        return True,'authored region material_id'
    if candidates:
        if len({base(k) for k in candidates})>1:return False,'ambiguous material identities; split region or author material_id'
        if any(compatible(k) and (not strict or k==entry['id'] or entries[k]['kind']=='variant') for k in candidates):return True,'named material in authored region'
        return False,'selected material contradicts named region'
    if families and mat(entry,'material_family') in families:
        # Generic ceramic/paper labels do not establish a specific optical carrier.
        if strict:return False,'specific carrier identity needs authored material_id or explicit material name'
        return True,'compatible generic authored material family'
    return False,'material identity not confirmed by base scene; author material_id or a specific region label'

def monochrome_target(st):
    text=fold(' '.join([st['style'],st['intent'],st['scene'],st['appearance']['look']]))
    return any(has(text,k) for k in ('monochrome','grayscale','greyscale','black and white','black-and-white','achromatic','黑白','灰阶','单色水墨')) and not re.search(r'\b(?:not|no|without)\s+(?:monochrome|gr[ae]yscale|black.and.white)\b',text)

# Conservative lexical negation, not a natural-language parser. Never turn a negated phrase into a positive hit.
NEG=re.compile(r'(?i)(?<!\w)(?:no|not|without|avoid|exclude|remove|do not add|don\'t add)\b\s*|不要(?:加|有)?|不(?:需(?:要)?|想要|要|加|含|使用)|没有|避免|去掉|无(?=[雾烟尘光])')
# Keep dotted catalog IDs intact in a negative clause, e.g. "without filter.post.bloom".
BOUNDARY=re.compile(r'[;,，；。!?\n]|(?<![a-z0-9_-])\.|\.(?![a-z0-9_-])|\b(?:but|with|instead|however|except)\b|但是|但要|改用|同时要|而是|保留')
def query_parts(query):
    text=fold(query);positives=[];negatives=[];cursor=0
    while True:
        m=NEG.search(text,cursor)
        if not m:positives.append(text[cursor:]);break
        positives.append(text[cursor:m.start()]);end=BOUNDARY.search(text,m.end());stop=end.start() if end else len(text)
        negatives.append(text[m.end():stop].strip());cursor=end.end() if end else len(text)
        if cursor>=len(text):break
    return ' '.join(x.strip() for x in positives if x.strip()).strip(),[x for x in negatives if x]

# Curated compositional hints, always candidates. Neither automatic bindings nor inferred intent.
HINTS={
 '青橙':('appearance.relation.split-temperature','appearance.relation.hue-harmony','appearance.hue.turquoise','appearance.hue.amber'),
 '冷暖对比':('appearance.relation.split-temperature',),
 '半透明':('material.mechanism.transmission','material.mechanism.subsurface','material.variant.frosted-glass'),
 '暖色':('appearance.relation.hue-harmony','appearance.hue.amber','appearance.hue.warm-gray'),
 '侧逆光':('light.relation.side-back-light',),
 '柔和的窗边自然光':('light.relation.window-field','light.relation.large-soft-source'),
 '柔和窗光':('light.relation.window-field','light.relation.large-soft-source'),
 '高调柔光':('appearance.family.highkey-soft','light.relation.large-soft-source'),
 'soft window light':('light.relation.window-field','light.relation.large-soft-source'),
 'teal and orange':('appearance.relation.split-temperature','appearance.relation.hue-harmony'),
 'translucent':('material.mechanism.transmission','material.mechanism.subsurface','material.variant.frosted-glass'),
 'side back light':('light.relation.side-back-light',),
}

# Medium-specific mappings: design from authorized visual language, never impose optical rendering.
# Family branches preserve actual item-specific value marks from catalog where available.
FAMILY_MARKS={
 'glass':('selective transparency shapes and separated edge highlights','reserved edge glints and interrupted wash shapes','distinct contour overlaps; a few structural interior edges only'),
 'metal':('coherent adjacent reflective planes; no invented mirror finish','limited sharp light reserves against broad value washes','contour and finish-specific directional marks, not tonal shine'),
 'textile':('fold planes and restrained weave or nap marks','broken wash edges and fold values following drape','fold contours and sparse weave-direction marks, not dense fabric hatching'),
 'leather':('seams and broad surface planes with finish-specific accents','controlled broad wash and selective seam accents','seams, folds and restrained grain lines'),
 'wood':('form planes and actual grain direction','dry or wet brush grain only where the existing medium uses it','grain along the form and structural joints, not added shading'),
 'stone':('large material planes and existing veins or granular marks','localized broken washes and mineral edge reserves','structural edges and sparse actual vein marks'),
 'construction':('receiving planes and existing joints or surface texture','broad architectural washes and selective rough marks','construction joints, contour and relief edges'),
 'ceramic':('clean body planes, restrained glaze accents if present','reserved rim highlights and smooth body washes','form contours, rim and actual joins; no painted glare'),
 'paper':('paper reserve and existing edges or folds','blank paper and wash edges; preserve absorbent mark behavior','paper edges and folds only, no photographic glow'),
 'liquid':('coherent ripple/reflection shapes and depth values','open paper reserves and connected ripple washes','surface boundaries and selective ripple structure'),
 'biological':('anatomical or organic form planes with local material-specific accents','organic silhouette, gentle local wash and existing fine marks','existing anatomical/organic contours and selective surface marks'),
 'synthetic':('existing shape planes and declared finish-specific accents','broad shape washes and restrained edge accents','shape contours, seams and declared finish structure'),
 'frozen-water':('existing ice/snow shapes, selective transmitted or reserved values','clear ice edges or snow paper reserves as appropriate','ice contours or snow accumulation outlines, no added glints'),
 'coating':('substrate form with coating-specific edge or mark boundaries','preserve existing ink/pigment washes and coating boundaries','mark edges and coating boundaries, not invented surface texture'),
}
def medium_clause(st,e,c,body,mat,color_ok):
    desc=fold(st['style']+' '+st['intent']);family=mat(e,'material_family');name=e['name_en'];v=FAMILY_MARKS.get(family)
    if not v:
        if e['kind']=='state':
            # State does not invent a new substrate. Preserve authored marks and existing distribution.
            if st['medium']=='lineart':return f'Keep the existing {name} state only where already drawn; represent permitted changes by existing structural edges or marks, without tonal fill or new texture.'
            return body+f' Show the {name} state only over its confirmed coverage using the existing mark/edge language, without extending the state to other regions.'
        return body
    if st['medium']=='lineart' or any(has(desc,x) for x in ('lineart','line art','line drawing','线稿')):
        return f'For the existing {name}, use {v[2]}; retain line-only language and leave value/color fills unchanged.'
    ink=any(has(desc,x) for x in ('ink wash','sumi-e','水墨','水彩','watercolor','watercolour'))
    cel=any(has(desc,x) for x in ('cel','cel-shaded','anime','赛璐璐','动漫'))
    if c['dimension']=='color':
        # Existing named material remains; no new palette. Distinct family channels.
        if family in ('glass','liquid'):channel='transmitted and reflected color shapes only where the existing drawing represents them'
        elif family=='metal':channel='existing reflected color planes distinct from the material finish'
        elif family in ('paper','coating'):channel='paper/pigment reserve and approved wash or fill colors'
        elif family=='biological':channel='the individual pigmentation and existing light/shadow color planes'
        else:channel='the declared body/dye/pigment color distinct from the approved receiving-plane colors'
        return f'For the existing {name}, preserve {channel}'+('; use the existing wash palette.' if ink else '; use discrete approved fills.' if cel else '; follow the existing illustration palette.')
    if ink:return f'For the existing {name}, use {v[1]}; do not introduce opaque photographic rendering.'+(' Retain existing tint if present.' if e['id']=='material.variant.colored-glass' else '')
    if cel:return f'For the existing {name}, use {v[0]} in discrete lit and shadow shapes; avoid smooth photorealistic gradients unless already approved.'
    # Use the entry-specific approved mapping and concrete family mark rule.
    generic='Express existing material in the host-approved value and mark language.'
    return (body+' ' if body and body!=generic else '')+f'For the existing {name}, use {v[0]} in the established illustration technique.'

SOURCE_LABELS={
 'clear-sun':('direct sun','direct sunlight','sunbeam','晴天直射','直射太阳'),
 'low-sun':('low sun','low-angle sun','low angle sun','低角度日光','夕阳'),
 'overcast-sky':('overcast','cloudy sky','阴天','阴云天光'),
 'twilight-sky':('twilight','blue hour','暮光','蓝调时刻'),
 'open-shade':('open shade','开放阴影'),
 'moonlit-field':('moonlight','moonlit','月光'),
 'cloud-break':('cloud break','cloud-break','云隙'),
 'tungsten-source':('tungsten','钨丝灯'), 'candle-source':('candle','烛光','蜡烛'),
 'led-source':('led','发光二极管'), 'fluorescent-source':('fluorescent','荧光灯'),
 'discharge-sign':('neon','discharge sign','霓虹'), 'projected-pattern':('projector','projection','投影'),
}
def source_matches(light,identity):
    short=identity.rsplit('.',1)[-1];declared=light.get('source_identity')
    if declared:
        d=declared.rsplit('.',1)[-1]
        if d==short or {d,short}=={'clear-sun','low-sun'}:return True
        return False
    desc=fold(' '.join([light['position'],light['quality'],light['strength']]))
    return any(has(desc,x) for x in SOURCE_LABELS.get(short,())) or short=='clear-sun' and any(has(desc,x) for x in SOURCE_LABELS['low-sun'])

def state_matches(region,entry,substrate,entries,mat):
    k=entry['id'];states=region.get('surface_state_ids',[])
    if k in states or substrate and k in mat(entries[substrate['entry']],'implicit_states'):return True
    # Match in authored semantic/response, not ID, unrelated global scene, or knowledge reason.
    text=fold(' '.join([region['semantic'],region['response']])).replace('-',' ')
    _,neg=query_parts(text)
    if any(any(has(part,a.replace('-',' ')) for a in entry['aliases']) for part in neg):return False
    return any(has(text,a.replace('-',' ')) for a in [*entry['aliases'],entry['id'].rsplit('.',1)[-1].replace('-',' ')])

EXPLICIT_EXCLUSIONS={
 'medium.relation.fog':('fog','mist','雾'), 'medium.relation.haze':('haze','薄霭'),
 'medium.relation.smoke':('smoke','烟','烟雾'), 'medium.relation.dust-in-air':('airborne dust','dust in air','空气尘埃'),
 'filter.imaging.film-grain':('film grain','grain','颗粒'), 'filter.post.bloom':('bloom','泛光'),
 'filter.imaging.flare':('lens flare','flare','眩光'), 'filter.imaging.halation':('halation','胶片光晕'),
}
def explicitly_excluded(st,entry_id):
    labels=EXPLICIT_EXCLUSIONS.get(entry_id,())
    # Check only explicit absence phrases in approved target, not arbitrary adjective in source evidence.
    for text in (st['intent'],st['style'],st['appearance']['look']):
        _,negative=query_parts(text)
        if any(has(part,label) for part in negative for label in labels):return True
    return False
