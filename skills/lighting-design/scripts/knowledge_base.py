#!/usr/bin/env python3
"""Read-only visual knowledge catalog, v0.8.7.
No graph compilation or approval, material identification, physical parameter recovery,
filter execution, provider calls, or image validation.
"""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse, collections, copy, hashlib, json, re, unicodedata
from pathlib import Path
from light_color import ROOT, schema_errors, LOCK_LABELS
from filter_brief import filter_brief, negation_needs_review
from production_diagnostics import SCOPES, diagnose, validate as validate_production
from scene_constraints import EXPLICIT_EXCLUSIONS, has, light_issues, material_match, monochrome_target, query_parts, HINTS, ROLE_ATTRIBUTES, medium_clause, IDENTITIES, source_matches, state_matches, explicitly_excluded
VERSION='0.8.7'
DB=ROOT/'assets'/'visual-knowledge'
DOMAINS=('light','appearance','material','filter','medium','perception','transfer')
DIMS={'light_field','shadow_geometry','value','color','output'}
MEDIA={'photo','video','3d','illustration','lineart','other'}
EVIDENCE={'observed','designed','inferred','unknown'}
CONFIRMED={'observed','designed'}
ID=re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}$')

def require(ok,msg):
    if not ok: raise ValueError(msg)

def nonblank(x):return isinstance(x,str) and bool(x.strip())
def ident(x):return isinstance(x,str) and ID.fullmatch(x) is not None
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def norm(x):return unicodedata.normalize('NFKC',x).casefold().strip()
def normalized_words(s):return re.sub(r'[_.-]+',' ',norm(s))
def strict_pairs(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'E_DUPLICATE_JSON_KEY: '+k);out[k]=v
    return out

def read_json(p):return json.loads(Path(p).read_text(encoding='utf-8'),object_pairs_hook=strict_pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError('E_NONFINITE: '+x)))
def read_lines(p):return [json.loads(l,object_pairs_hook=strict_pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError('E_NONFINITE: '+x))) for l in Path(p).read_text(encoding='utf-8').splitlines() if l.strip()]
def check_schema(x,s,label):
    errors=schema_errors(x,s);require(not errors,label+': '+'; '.join(errors))
def valid_ids(v,known,label,minimum=0):
    require(isinstance(v,list) and len(v)>=minimum and all(ident(x) for x in v),label+': invalid list')
    require(len(v)==len(set(v)) and set(v)<=set(known),label+': duplicate or unknown ID')

# Stored catalog uses one core plus conditional extensions, not parallel domain engines.
MAT_DEFAULTS={'eligible_families':[], 'material_family':'', 'mechanisms':[], 'specular_carrier':'', 'scale_response':{}, 'layers':[], 'variant_of':'', 'implicit_states':[]}
def mat(e,key):return e.get('material_profile',{}).get(key,MAT_DEFAULTS[key])
def source_ids(e):return [x['source_id'] for x in e['source_refs']]

# These declared facts are design/observation attestations reviewed against actual scene evidence, not computed measurements.
# Source-sensitive gates must cover each bound receiver and the exact relevant source path.
SOURCE_GATES={'apparent-source-extent','receiver-relief','occlusion-boundary','transmission-path','optical-convergence-path','source-coverage','projection-path','temporal-events','scattering-path'}
PATH_GATES={'transmission-path','optical-convergence-path'}

def alias_index(entries):
    idx=collections.defaultdict(set)
    for k,e in entries.items():
        for n in [k,*e['aliases']]:idx[norm(n)].add(k)
    return {k:sorted(v) for k,v in sorted(idx.items())}

def load_catalog(db=DB):
    db=Path(db);schemas={k:read_json(db/'schemas'/f'{k}.schema.json') for k in ('entry','recipe','source','selection')}
    sources=read_json(db/'sources'/'registry.json');require(isinstance(sources,dict) and sources,'E_SOURCE_REGISTRY')
    for k,s in sources.items():
        check_schema(s,schemas['source'],'source '+k);require(ident(k) and k==s['id'],'E_SOURCE_ID')
        for f in ('publication_date','accessed_at','verified_at'):
            require(s[f]=='unknown' or re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?',s[f]),'E_SOURCE_DATE: '+k+' '+f)
        require(s['access_mode'] in ('local-authored','direct-official-web') or s['verified_at']=='unknown','E_UNSUPPORTED_DIRECT_SOURCE_VERIFICATION: '+k)
    entries={};domain_rows={}
    for d in DOMAINS:
        rows=read_lines(db/'entries'/f'{d}.jsonl');require(rows,'E_EMPTY_DOMAIN: '+d);domain_rows[d]=rows
        for e in rows:
            check_schema(e,schemas['entry'],'entry');k=e['id'];require(ident(k) and k.startswith(d+'.') and e['domain']==d and k not in entries,'E_ENTRY_ID: '+str(k))
            require(e['version']==VERSION,'E_ENTRY_VERSION: '+k)
            valid_ids(source_ids(e),sources,k+' sources',1)
            require(all((sources[x['source_id']]['source_class']=='design-rule')==(x['claim_type']=='authored-design') for x in e['source_refs']),'E_SOURCE_CLAIM_CLASS: '+k)
            require((d=='filter')==('filter_profile' in e) and (d=='medium')==('medium_profile' in e),'E_DOMAIN_PROFILE: '+k)
            require((d=='material' and e['kind'] in ('identity','variant','state'))==('material_profile' in e),'E_MATERIAL_PROFILE: '+k)
            require(not (e['knowledge_role'] in ('explanation','diagnostic') and e['use']!='review'),'E_REVIEW_ROLE: '+k)
            if d=='filter':
                fp=e['filter_profile'];require(fp['mechanism_stage']==e['stage'] and fp['visual_simulation_allowed']==(e['use']=='simulation'),'E_FILTER_STAGE: '+k)
            require(e['verification']['visual']=='not_performed','E_UNSUPPORTED_VISUAL_CLAIM: '+k)
            require(type(e['min_sources']) is int and 0<=e['min_sources']<=8,'E_MIN_SOURCES: '+k)
            require(set(e['protect'])<=set(LOCK_LABELS),'E_PROTECTION: '+k)
            dims=[c['dimension'] for c in e['clauses']];require(len(dims)==len(set(dims)),'E_DUPLICATE_DIM: '+k)
            require(e['use']=='review' if not dims else e['use']!='review','E_USE_CLAUSES: '+k)
            for c in e['clauses']:
                require(c['dimension'] not in c['requires_dimensions'] and not set([c['dimension'],*c['requires_dimensions']])&set(e['protect']),'E_SELF_PROTECTION: '+k)
            require(not (d in ('perception','transfer') and e['clauses']),'E_EXPLANATION_EXECUTABLE: '+k)
            require(not (d=='filter' and e['stage'] in ('capture','imaging') and e['use']=='design'),'E_CAPTURE_EXECUTABLE: '+k)
            entries[k]=e
    families={mat(e,'material_family') for e in entries.values() if e['kind'] in ('identity','variant')}
    require('' not in families,'E_MATERIAL_FAMILY')
    for k,e in entries.items():
        for f in ('requires','related','conflicts'):
            valid_ids(e[f],entries,k+' '+f);require(k not in e[f],'E_SELF_REFERENCE: '+k)
        valid_ids(mat(e,'implicit_states'),entries,k+' states');require(k not in mat(e,'implicit_states'),'E_SELF_REFERENCE: '+k)
        for kind,targets in e['links'].items():
            valid_ids(targets,entries,k+' '+kind);require(k not in targets and set(targets)<=set(e['related']),'E_SEMANTIC_LINK: '+k)
        require(not set(e['requires'])&set(e['conflicts']),'E_CONTRADICTORY_REQUIREMENT: '+k)
        for group in e['requires_any']:
            valid_ids(group,entries,k+' requires_any',1);require(k not in group,'E_SELF_REFERENCE: '+k)
            require(set(group)-set(e['conflicts']),'E_IMPOSSIBLE_ALTERNATIVES: '+k)
        require(all(entries[x]['use']!='review' and entries[x]['status']=='active' for x in e['requires']+[x for group in e['requires_any'] for x in group]),'E_NONEXECUTABLE_REQUIREMENT: '+k)
        for r in e['conflicts']:require(k in entries[r]['conflicts'],'E_ASYMMETRIC_CONFLICT: '+k+' '+r)
        require(all(entries[x]['status']=='active' for x in e['requires']+e['related']+mat(e,'implicit_states')) or e['status']=='deprecated','E_DEPRECATED_DEPENDENCY: '+k)
        require(set(mat(e,'eligible_families'))<=families,'E_STATE_FAMILY: '+k)
        if e['kind'] in ('identity','variant'):
            require(mat(e,'material_family') and mat(e,'specular_carrier') and mat(e,'mechanisms'),'E_MATERIAL_FIELDS: '+k)
            require(all('material.mechanism.'+m in entries and 'material.mechanism.'+m in e['related'] for m in mat(e,'mechanisms')),'E_MECHANISM_LINK: '+k)
            if mat(e,'scale_response'):require(set(mat(e,'scale_response'))=={'macro','meso','micro'} and all(nonblank(x) for x in mat(e,'scale_response').values()),'E_MATERIAL_SCALE: '+k)
        else:require(not (mat(e,'material_family') or mat(e,'mechanisms') or mat(e,'specular_carrier') or mat(e,'variant_of') or mat(e,'implicit_states')),'E_UNEXPECTED_MATERIAL_FIELDS: '+k)
        if e['kind']=='variant':
            b=mat(e,'variant_of');require(b in entries and entries[b]['kind']=='identity' and mat(entries[b],'material_family')==mat(e,'material_family'),'E_VARIANT: '+k)
            require(all(entries[x]['kind']=='state' and mat(e,'material_family') in mat(entries[x],'eligible_families') for x in mat(e,'implicit_states')),'E_VARIANT_STATE: '+k)
        else:require(not mat(e,'variant_of'),'E_VARIANT: '+k)
        if e['kind']=='state':require(mat(e,'eligible_families'),'E_STATE_FAMILY: '+k)
    # Required dependencies must be acyclic. Related links and symmetric conflicts are not prerequisites.
    done=set();active=set()
    def visit(k):
        if k in done:return
        require(k not in active,'E_DEPENDENCY_CYCLE: '+k);active.add(k)
        for r in entries[k]['requires']+[x for group in entries[k]['requires_any'] for x in group]:visit(r)
        active.remove(k);done.add(k)
    for k in entries:visit(k)
    recipes={}
    for r in read_lines(db/'recipes'/'combinations.jsonl'):
        check_schema(r,schemas['recipe'],'recipe');k=r['id'];require(ident(k) and k.startswith('recipe.') and k not in recipes and r['version']==VERSION,'E_RECIPE_ID')
        valid_ids(r['entries'],entries,k+' entries',1);valid_ids(r['optional'],entries,k+' optional');require(not set(r['entries'])&set(r['optional']),'E_RECIPE_DUPLICATE')
        require(all(entries[x]['status']=='active' for x in r['entries']+r['optional']),'E_RECIPE_DEPRECATED');recipes[k]=r
    taxonomy=read_json(db/'taxonomy.json');require(taxonomy.get('version')==VERSION and taxonomy.get('domains')=={d:sorted({e['facet'] for e in domain_rows[d]}) for d in DOMAINS},'E_TAXONOMY')
    aliases=read_json(db/'terminology'/'aliases.json');require(aliases==alias_index(entries),'E_ALIAS_INDEX_STALE')
    migration=read_json(db/'migration-audit.json');require(isinstance(migration,dict) and migration,'E_MIGRATION_AUDIT')
    for k,v in migration.items():valid_ids(v,entries,k+' audit mapping',1)
    revision=read_json(db/'professional-revision.json');require(revision.get('version')==VERSION and set(revision.get('entries',{}))==set(entries),'E_REVISION_AUDIT')
    # All executable data and schemas are bound to proposal approval; edit any of them and re-review.
    h=digest({'entries':domain_rows,'sources':sources,'schemas':schemas,'recipes':recipes,'taxonomy':taxonomy,'aliases':aliases,'migration':migration,'revision':revision})
    return {'version':VERSION,'entries':entries,'sources':sources,'recipes':recipes,'taxonomy':taxonomy,'aliases':aliases,'migration':migration,'revision':revision,'schemas':schemas,'sha256':h}


def excluded_candidates(cat, terms):
    """Match whole negative phrases first; don't turn a short alias into a substring rule."""
    if not terms:
        return set()
    labels = dict(cat['aliases'])
    for entry_id, names in EXPLICIT_EXCLUSIONS.items():
        if entry_id in cat['entries']:
            for name in names:
                labels.setdefault(name, [entry_id])
    filters = [k for k, e in cat['entries'].items() if e['domain'] == 'filter']
    for name in ('filter', 'filters', '滤镜'):
        labels.setdefault(name, filters)
    excluded = set()
    for term in terms:
        # A complete alias wins over ambiguous nested names (胶片光晕 vs 光晕).
        if term in labels:
            excluded.update(labels[term])
            continue
        # Split only fully recognized lists. This accepts 雾和烟 without treating
        # single-character material names as arbitrary substrings (e.g. 水 in 水彩).
        parts = [part.strip() for part in re.split(r'、|和|或者|或|以及|及|无|\b(?:and|or)\b', term)]
        if len(parts) > 1 and all(part in labels for part in parts):
            for part in parts:
                excluded.update(labels[part])
            continue
        for name, ids in cat['aliases'].items():
            if len(name) >= 2 and has(term, name):
                excluded.update(ids)
    return excluded


def search(query,domain=None,limit=8,db=DB,summary=False,*,medium=None,facet=None,family=None,use=None,stage=None,path=None,dimensions=(),slot=None):
    require(nonblank(query),'E_QUERY');require(type(limit) is int and 1<=limit<=50,'E_LIMIT');require(domain is None or domain in DOMAINS,'E_DOMAIN');require(medium is None or medium in MEDIA,'E_MEDIUM');require(use is None or use in ('design','review','simulation'),'E_USE')
    require(path is None or path in ('generate','edit','grade','transfer'),'E_PATH');require(set(dimensions)<=DIMS,'E_DIMENSION_FILTER')
    cat=load_catalog(db);positive,negative=query_parts(query);q=norm(positive);qw=normalized_words(q);hits=[];words=set(re.findall(r'[\w]+',qw));exact=[]
    excluded=excluded_candidates(cat,negative)
    require(slot is None or nonblank(slot),'E_SLOT')
    possible_exact=sorted(k for k,e in cat['entries'].items() if e['status']=='active' and (q in {norm(x) for x in [k,*e['aliases']]} or qw in {normalized_words(x) for x in [k,*e['aliases']]}))
    # Review notes are strictly opt-in and never add a ranked catalog candidate.
    advice = ""
    if domain == 'filter' and not possible_exact and medium in (None, 'photo', 'video'):
        if negation_needs_review(norm(query), cat['entries']):
            advice = '先不加滤镜，区分被禁的机制与禁改的内容；不要把检索候选当成采用。'
        else:
            advice = filter_brief(norm(query), q, cat['entries'])
    # Do not let a shorter contextual hint displace an exact catalog alias.
    hints={k:130-i for phrase,ids in HINTS.items() if phrase in q and (not possible_exact or phrase==q) for i,k in enumerate(ids)}
    for k,e in cat['entries'].items():
        if not q or k in excluded or e['status']!='active' or domain and e['domain']!=domain or medium and medium not in e['media'] or facet and e['facet']!=facet or use and e['use']!=use or stage and e['stage']!=stage:continue
        if slot and slot not in e['semantic_slots']:continue
        if family and not (mat(e,'material_family')==family or family in mat(e,'eligible_families')):continue
        if path=='grade' and e['use']!='review' and e['domain'] in ('light','material','medium'):continue
        if dimensions and e['use']!='review' and not any(c['dimension'] in dimensions and set(c['requires_dimensions'])<=set(dimensions) for c in e['clauses']):continue
        names={norm(x) for x in [k,*e['aliases']]};nn={normalized_words(n) for n in names}
        score=0
        if q in names or qw in nn:score=120;exact.append(k)
        elif any(qw in n for n in nn):score=45
        elif any(len(n)>=2 and n in q and not n.isascii() for n in names):score=35
        elif e['knowledge_role']=='diagnostic' and any(n.isascii() and ' ' in n and has(q,n) for n in names):score=35
        tags=set(re.findall(r'[\w]+',' '.join(normalized_words(x) for x in e['tags']+[e['facet'],e['domain'],mat(e,'material_family')])))
        score+=12*len(words&tags)+4*len(words&set(' '.join(nn).split()))
        if k in hints:score=max(score,hints[k])
        if score:hits.append((score,k,e))
    if possible_exact: hits=[x for x in hits if x[1] in exact or (exact and x[1] in hints)]
    hits.sort(key=lambda x:(-x[0],x[1]));keys=('id','domain','kind','facet','name_zh','name_en','aliases','media','stage','use','semantic_slots','knowledge_role')
    note = ('仅供设计复核，未执行：' + advice) if advice else 'Context filters precede ranking. A result is not an observation, a chosen material, or approval. Ambiguous aliases need role/context; no default fallback.'
    return {'status':'ambiguous_candidates_only' if len(exact)>1 else 'context_excluded_exact' if possible_exact and not exact else 'candidates_only','query':query,'positive_query':positive,'excluded_phrases':negative,'excluded_candidates':sorted(excluded),'intent_review_required':bool(negative or hints or advice or len(exact)>1),'catalog_sha256':cat['sha256'],'exact_matches':sorted(exact),'unfiltered_exact_candidates':[{'id':k,'slots':cat['entries'][k]['semantic_slots'],'stage':cat['entries'][k]['stage']} for k in possible_exact],'matches':[{'score':n,'entry':{key:e[key] for key in keys} if summary else e} for n,k,e in hits[:limit]],'note':note}


def permissions(g,policy):
    st=g['state'];editing=st['path'] in ('edit','grade') or any(r['role']=='source' for r in st['references'])
    allowed=(set(st['changes']) if editing else set(LOCK_LABELS))-set(st['protected'])
    scope=g['transfer']['contract']['scope'] if g['transfer'] else 'joint'
    if scope=='tone' or st['path']=='grade':allowed&={'value','color','output'}
    if scope=='lighting':allowed&={'light_field','shadow_geometry','value'} # No free palette or output design in lighting-only transfer.
    if policy!='authorized_color':allowed.discard('color')
    physical=bool(allowed&{'light_field','shadow_geometry'}) and scope!='tone' and st['path']!='grade'
    return allowed,physical,scope,editing


def canonical_selection(s):
    s=copy.deepcopy(s)
    for b in s['bindings']:
        for k in ('regions','sources','dimensions'):b[k]=sorted(b[k])
    s['bindings'].sort(key=lambda b:(b['entry'],tuple(b['regions']),tuple(b['sources']),b['use'],tuple(b['dimensions'])))
    for f in s['facts']:
        f['regions']=sorted(f['regions']);f['sources']=sorted(f['sources']);f['entries']=sorted(f['entries'])
        if 'contributions' in f:f['contributions'].sort(key=lambda x:(x['region'],x['source']))
    s['facts'].sort(key=lambda x:digest(x))
    s['reference_evidence'].sort(key=lambda x:x['id'])
    for a in s['effect_authorizations']:
        a['regions']=sorted(a['regions']);a['dimensions']=sorted(a['dimensions'])
    s['effect_authorizations'].sort(key=lambda x:digest(x))
    return s

def validate_selection(g,s,cat):
    check_schema(s,cat['schemas']['selection'],'selection');require(s['task_id']==g['state']['task_id'],'E_TASK_ID');require(len(s['bindings'])<=96,'E_BINDING_LIMIT')
    regs={r['id']:r for r in g['state']['regions'] if r['evidence']!='unknown'};lights={l['id']:l for l in g['state']['lights'] if l['evidence']!='unknown'}
    entries=cat['entries'];bs=canonical_selection(s)['bindings'];seen=set();per=collections.defaultdict(list)
    for r in regs.values():
        if 'material_id' in r:
            k=r['material_id'];require(k in entries and entries[k]['kind'] in ('identity','variant'),'E_BASE_MATERIAL_ID: '+str(k))
            require(material_match(r,entries[k],entries,mat)[0],'E_BASE_MATERIAL_IDENTITY: '+r['id'])
    for l in lights.values():
        if 'source_identity' in l:require(l['source_identity'] in entries and l['source_identity'].rsplit('.',1)[-1] in IDENTITIES and l['kind']=='direct','E_BASE_SOURCE_IDENTITY: '+l['id'])
    for r in regs.values():
        states=r.get('surface_state_ids',[]);valid_ids(states,entries,'authored surface state IDs');require(all(entries[k]['kind']=='state' for k in states),'E_BASE_SURFACE_STATE')
        if 'material_id' in r:
            substrate=entries[r['material_id']];require(all(mat(substrate,'material_family') in mat(entries[k],'eligible_families') for k in states),'E_BASE_STATE_FAMILY: '+r['id'])
        implicit=set(mat(entries[r['material_id']],'implicit_states')) if 'material_id' in r else set()
        for k in set(states)|implicit:require(not set(entries[k]['conflicts'])&(set(states)|implicit),'E_BASE_STATE_CONFLICT: '+r['id'])
    require(len(s['facts'])<=192 and len(s['reference_evidence'])<=64 and len(s['effect_authorizations'])<=96,'E_CONTEXT_LIMIT')
    ref_ids={r['id']:r for r in g['state']['references']}
    seen_obs=set()
    for obs in s['reference_evidence']:
        require(ident(obs['id']) and obs['id'] not in seen_obs,'E_OBSERVATION_ID');seen_obs.add(obs['id'])
        require(obs['reference_id'] in ref_ids and ref_ids[obs['reference_id']]['role'] in ('lighting','tone','style','material','source'),'E_OBSERVATION_REFERENCE_ROLE')
        require(set(obs['authorized_attributes'])<=ROLE_ATTRIBUTES[ref_ids[obs['reference_id']]['role']],'E_REFERENCE_ATTRIBUTE_SCOPE')
        # Evidence is review-only; competing explanations cannot grant permissions or introduce targets.
        require(len(obs['hypotheses'])<=8 and len(obs['unknowns'])<=32,'E_OBSERVATION_LIMIT')
    fact_seen=set();coverage_roles={}
    for f in s['facts']:
        valid_ids(f['regions'],regs,'fact regions',1);valid_ids(f['sources'],lights,'fact sources');valid_ids(f['entries'],entries,'fact entries',1)
        require(all(f['predicate'] in entries[k]['gates'] for k in f['entries']),'E_FACT_ENTRY_GATE')
        require(set(f['sources'])<={l for r in f['regions'] for l in regs[r]['sources']},'E_FACT_SOURCE_PATH')
        require(f['predicate'] not in SOURCE_GATES or f['sources'],'E_FACT_SOURCE_REQUIRED')
        pred=f['predicate']
        optional={'extent':{'apparent-source-extent'},'view_relation':{'polarized-interface'},'distribution':{'medium-extent','state-coverage'},'contributions':{'source-coverage'}}
        for key,types in optional.items():
            require((key in f)==(pred in types),'E_FACT_QUALIFIER: '+pred+' '+key)
        if pred=='source-coverage':
            pairs=[(x['region'],x['source']) for x in f['contributions']]
            expected={(r,l) for r in f['regions'] for l in f['sources'] if l in regs[r]['sources']}
            require(len(pairs)==len(set(pairs)) and set(pairs)==expected,'E_COVERAGE_PAIRS')
            if f['evidence'] in CONFIRMED:
                for x in f['contributions']:
                    key=(x['region'],x['source']);require(key not in coverage_roles or coverage_roles[key]==x['role'],'E_CONTRIBUTION_CONFLICT: '+str(key));coverage_roles[key]=x['role']
                for r in f['regions']:
                    roles=[x['role'] for x in f['contributions'] if x['region']==r];dominant=roles.count('dominant');co=roles.count('co-dominant')
                    require((dominant==1 and co==0) or (dominant==0 and co>=2),'E_COVERAGE_HIERARCHY: '+r)
        if f['predicate'] in PATH_GATES:
            require(f.get('carrier_region') in regs and f['carrier_region'] not in f['regions'] and f.get('path_kind') in ('reflective','refractive','transmissive'),'E_PATH_CARRIER')
            require(set(f['sources'])<=set(regs[f['carrier_region']]['sources']),'E_PATH_CARRIER_SOURCE')
            require(f['predicate']!='transmission-path' or f['path_kind'] in ('refractive','transmissive'),'E_PATH_KIND')
            require(f['predicate']!='optical-convergence-path' or f['path_kind'] in ('reflective','refractive'),'E_PATH_KIND')
        else:require('carrier_region' not in f and 'path_kind' not in f,'E_UNUSED_PATH_CARRIER')
        fid=(f['predicate'],tuple(sorted(f['entries'])),tuple(sorted(f['regions'])),tuple(sorted(f['sources'])),f.get('carrier_region'),f.get('path_kind'))
        require(fid not in fact_seen,'E_DUPLICATE_FACT');fact_seen.add(fid)

    for b in bs:
        k=b['entry'];require(k in entries and entries[k]['status']=='active','E_ENTRY: '+k);e=entries[k]
        valid_ids(b['regions'],regs,k+' regions',1);valid_ids(b['sources'],lights,k+' sources')
        require(b['use']=='review' or b['use']==e['use'],'E_WRONG_USE: '+k)
        avail={c['dimension'] for c in e['clauses']};require(set(b['dimensions'])<=avail,'E_UNKNOWN_DIMENSION: '+k)
        require(bool(b['dimensions'])==(b['use']!='review'),'E_REVIEW_DIMENSION: '+k)
        if b['use']=='review':require(b['priority']=='preferred','E_REVIEW_PRIORITY: '+k)
        require(not (e['domain'] in ('appearance','perception','transfer','filter') and b['sources'] and k!='filter.capture.polarizer'),'E_NONPHYSICAL_SOURCE: '+k)
        if b['sources']:
            union={l for r in b['regions'] for l in regs[r]['sources']};require(set(b['sources'])<=union,'E_UNBOUND_SOURCE: '+k)
        for r in b['regions']:
            dedup=(k,r,tuple(b['sources']),b['use']);require(dedup not in seen,'E_DUPLICATE_BINDING: '+k+' '+r);seen.add(dedup);per[r].append(b)
        if e['kind'] in ('identity','variant','state'):require(len(b['regions'])==1,'E_MATERIAL_REGION: '+k)
    for a in s['effect_authorizations']:
        require(a['entry'] in entries and entries[a['entry']]['domain']=='filter','E_EFFECT_AUTHORIZATION_ENTRY')
        valid_ids(a['regions'],regs,'effect authorization regions',1)
        require(set(a['dimensions'])<=DIMS and a['dimensions'],'E_EFFECT_AUTHORIZATION_DIMENSIONS')
    # Evaluate active declarations for conflicts. Review-only observations can coexist as alternatives, but do not authorize design.
    for r,bb in per.items():
        selected=[b for b in bb if b['use']!='review' and b['evidence'] in CONFIRMED]
        materials=[b for b in bb if entries[b['entry']]['kind'] in ('identity','variant') and b['evidence'] in CONFIRMED]
        require(len(materials)<=1,'E_MATERIAL_IDENTITY_CONFLICT: '+r)
        active_ids={b['entry'] for b in selected}
        if materials:active_ids.update(mat(entries[materials[0]['entry']],'implicit_states'));active_ids.add(materials[0]['entry'])
        # State and look contradictions on same region; explicit source quality/direction conflicts only on overlapping source assignments.
        for b in selected:
            e=entries[b['entry']];conflict=set(e['conflicts'])&active_ids
            if e['domain']=='light':
                conflict={k for k in conflict if any(x['entry']==k and set(b['sources'])&set(x['sources']) for x in selected)}
            require(not conflict,'E_CONFLICT: '+r+' '+e['id']+' '+','.join(sorted(conflict)))
        for i,a in enumerate(selected):
            ea=entries[a['entry']];group=ea['exclusive_group']
            if not group:continue
            for b in selected[i+1:]:
                eb=entries[b['entry']]
                if group==eb['exclusive_group'] and a['entry']!=b['entry']:
                    if ea['domain']=='light' and not set(a['sources'])&set(b['sources']):continue
                    raise ValueError('E_EXCLUSIVE_GROUP: '+r+' '+group)
        # Even implicit variant states must not conflict with explicit finish declarations.
        for k in active_ids:
            if entries[k]['kind']=='state':require(not set(entries[k]['conflicts'])&active_ids,'E_STATE_CONFLICT: '+r+' '+k)
        if materials:
            implicit=set(mat(entries[materials[0]['entry']],'implicit_states'));require(not implicit&{b['entry'] for b in selected},'E_REDUNDANT_VARIANT_STATE: '+r)
            family=mat(entries[materials[0]['entry']],'material_family')
            for b in selected:
                e=entries[b['entry']]
                if e['kind']=='state':require(family in mat(e,'eligible_families'),'E_STATE_FAMILY: '+r+' '+e['id'])
    issues=light_issues(lights,bs,entries)
    require(not issues,'; '.join(issues))
    return regs,lights,per,bs


def rid_for(entry,regions,sources,dimension):return 'kb-'+digest({'entry':entry,'regions':sorted(regions),'sources':sorted(sources),'dimension':dimension})[:28]
def edge(rid,axis,regions,sources,dims,text,review,critical=False):return {'id':rid,'axis':axis,'scale':'meso','regions':list(regions),'sources':list(sources),'reference_relations':[],'intent':'design','dimensions':list(dims),'instruction':text,'review':review,'critical':critical}


def propose(graph,selection,db=DB):
    require('knowledge_refs' not in graph,'E_REBASE: resolve against graph without previous knowledge relations')
    cat=load_catalog(db);regs,lights,per,bs=validate_selection(graph,selection,cat);s=canonical_selection(selection)
    E=cat['entries'];allowed,physical,scope,editing=permissions(graph,s['color_policy']);medium=graph['state']['medium'];abstract=medium in ('illustration','lineart','other');color_ok='color' in allowed
    proposals=[];withheld=[];blocked=[];diagnostics=[];couplings=[];anchors=[];slot={};pending_deps=[]
    def hold(b,reason,dimension=None,review=False):
        rec={'entry':b['entry'],'regions':b['regions'],'dimension':dimension,'reason':reason,'priority':b['priority'],'status':'review_only' if review else 'withheld'};withheld.append(rec)
        if b['priority']=='required' and not review:blocked.append(rec)
    def known_material(r,strict=False):
        return next((b for b in per[r] if E[b['entry']]['kind'] in ('identity','variant') and b['evidence'] in CONFIRMED and material_match(regs[r],E[b['entry']],E,mat,strict)[0]),None)
    def active_entries(r):
        return {b['entry'] for b in per[r] if b['use']!='review' and b['evidence'] in CONFIRMED}
    def matching_facts(predicate,b,r):
        relevant=set(b['sources'])&set(regs[r]['sources'])
        return [f for f in s['facts'] if f['predicate']==predicate and b['entry'] in f['entries'] and r in f['regions'] and f['evidence'] in CONFIRMED and
                (predicate not in SOURCE_GATES or relevant and relevant==(set(f['sources'])&set(regs[r]['sources']))) and
                all(lights[l]['evidence'] in CONFIRMED for l in f['sources'])]
    def path_support(f):
        cr=f['carrier_region'];m=known_material(cr,strict=True)
        if not m or regs[cr]['evidence'] not in CONFIRMED:return False
        if m['sources'] and not set(f['sources'])<=set(m['sources']):return False
        e=E[m['entry']];mechs=set(mat(e,'mechanisms'))
        if f['path_kind']=='reflective':
            states=set(mat(e,'implicit_states'))|{x['entry'] for x in per[cr] if x['evidence'] in CONFIRMED and x['use']!='review' and E[x['entry']]['kind']=='state'}
            return 'specular' in mechs and mat(e,'specular_carrier')!='weak' and 'material.state.matte' not in states
        if f['path_kind']=='refractive':return {'refraction','transmission'}<=mechs
        return 'transmission' in mechs
    def add(b,e,rel,condition,depends=(),extra_entries=()):
        require(len(rel['instruction'])<=1800,'E_CLAUSE_LENGTH');p={'id':rel['id'],'entries':[e['id'],*extra_entries],'basis':b['reason'],'knowledge_basis':e['basis'],'evidence':b['evidence'],'source_refs':e['source_refs'],'verification':e['verification'],'gates':e['gates'],'condition':condition,'avoid':e['avoid'],'repair':e['repair'],'source_ids':source_ids(e),'requires':list(depends),'relation':rel};proposals.append(p);return p
    for b in bs:
        k=b['entry'];e=E[k];rr=b['regions'];src=b['sources'];domain=e['domain'];kind=e['kind'];names=', '.join(regs[r]['semantic'] for r in rr)
        if kind in ('identity','variant') and b['evidence'] in CONFIRMED:
            matched,why=material_match(regs[rr[0]],e,E,mat)
            if not matched:hold(b,'E_MATERIAL_SCENE_MISMATCH: '+why,review=b['use']=='review');continue
        if b['use']=='review':hold(b,'Reference/interpretation only: '+e['conditions'],review=True);continue
        if b['evidence'] not in CONFIRMED:hold(b,'Unconfirmed observation or inference cannot become a design relation');continue
        if any(regs[r]['evidence'] not in CONFIRMED for r in rr) or any(lights[l]['evidence'] not in CONFIRMED for l in src):hold(b,'Unconfirmed receiver/source evidence; re-author the actual target before binding');continue
        if medium not in e['media']:hold(b,'Knowledge effect not applicable to host medium');continue
        if explicitly_excluded(graph['state'],k):hold(b,'E_TARGET_EXCLUSION: target explicitly excludes this effect');continue
        if domain=='light' and k.rsplit('.',1)[-1] in IDENTITIES and (not src or any(not source_matches(lights[l],k) for l in src)):
            hold(b,'E_SOURCE_IDENTITY_UNCONFIRMED: author actual source identity in base graph before selecting this mechanism');continue
        if e['min_sources'] and (len(src)<e['min_sources'] or any(not set(src)&set(regs[r]['sources']) for r in rr)):
            hold(b,'Requires actual source-to-receiver binding; no invented light');continue
        # Explicit declared context gates; unknown/inferred statements never satisfy an executable condition.
        failures=[];bound_facts=[]
        for predicate in e['gates']:
            for r in rr:
                facts=matching_facts(predicate,b,r)
                if predicate in PATH_GATES:facts=[f for f in facts if path_support(f)]
                if predicate=='apparent-source-extent':
                    desired={'light.relation.large-soft-source':'large','light.relation.small-hard-source':'small'}.get(k)
                    if desired:facts=[f for f in facts if f['extent']==desired]
                    facts=[f for f in facts if all(lights[l].get('apparent_extent',f['extent'])==f['extent'] for l in f['sources'])]
                if predicate=='polarized-interface':facts=[f for f in facts if f['view_relation']=='supportive']
                if not facts:failures.append(predicate+'@'+r)
                else:
                    # Reject competing confirmed paths/qualifiers rather than silently picking a favorable one.
                    def fingerprint(f):
                        return digest({q:f[q] for q in ('extent','view_relation','distribution','carrier_region','path_kind','contributions') if q in f})
                    if len({fingerprint(f) for f in facts})>1:failures.append('ambiguous-'+predicate+'@'+r)
                    else:bound_facts.append((r,facts[0]))
        if failures:
            hold(b,'Missing confirmed scoped prerequisites: '+', '.join(failures));continue

        if k=='light.relation.bounce-fill' and not any(lights[x].get('kind')=='indirect' and lights[x].get('parent') in lights for x in src):hold(b,'Bounce requires a known indirect source with a known parent');continue
        if k=='light.relation.light-temporal-continuity' and medium!='video':hold(b,'Temporal continuity requires a video/world-state task');continue
        if domain in ('light','medium') and not physical:hold(b,'Physical light/medium relation not authorized in grade or tone-only task');continue
        if domain=='material':
            if kind in ('identity','variant','state') and (not physical or not src or any(not set(src)&set(regs[r]['sources']) for r in rr)):
                hold(b,'Material response remains review-only without known receiving light and physical-response permission');continue
            if editing and b['evidence']=='designed' and 'material' not in allowed:hold(b,'New material or surface state not authorized in this source edit');continue
            if kind=='state':
                substrate=known_material(rr[0])
                if not substrate:hold(b,'Surface state requires confirmed substrate identity on same region');continue
                if not state_matches(regs[rr[0]],e,substrate,E,mat):hold(b,'E_SURFACE_STATE_UNCONFIRMED: author actual state and coverage in target region first');continue
        if domain=='filter' and e['use']=='simulation' and 'output' not in allowed:hold(b,'Capture-like simulation requires explicit output permission');continue
        if domain=='filter':
            needed={d for c in e['clauses'] if c['dimension'] in b['dimensions'] for d in [c['dimension'],*c['requires_dimensions']]}
            if not any(a['entry']==k and set(rr)<=set(a['regions']) and needed<=set(a['dimensions']) for a in s['effect_authorizations']):hold(b,'E_EFFECT_AUTHORIZATION: explicit current filter effect, regions and dimensions required');continue
            if k=='filter.capture.black-white-filter' and (not monochrome_target(graph['state']) or s['color_policy']!='achromatic' or (editing and 'color' in graph['state']['changes'])):
                hold(b,'E_MONOCHROME_TARGET: filtration is not permission to desaturate a color scene');continue
        if k=='filter.capture.polarizer':
            mm=[known_material(r,strict=True) for r in rr]
            if any(not m or 'dielectric' not in mat(E[m['entry']],'mechanisms') or 'conductor' in mat(E[m['entry']],'mechanisms') for m in mm):hold(b,'Selective polarizer simulation requires a confirmed dielectric interface; bare metal/unknown substrate not supported');continue
        for c in e['clauses']:
            dim=c['dimension']
            if dim not in b['dimensions']:continue
            if medium=='lineart' and dim=='color':hold(b,'Lineart knowledge preserves the existing line palette; author any explicitly permitted colored lines in the base design',dim);continue
            dims=[dim,*c['requires_dimensions']]
            if not set(dims)<=allowed:hold(b,'Required dimensions outside user/host permissions: '+','.join(sorted(set(dims)-allowed)),dim);continue
            if not color_ok:
                body=c['abstract_locked'] if abstract else c['locked_color']
                if not body:hold(b,'No safe color-preserving representation for this effect',dim);continue
            elif abstract:body=c['abstract']
            else:body=c['text']
            if not body:hold(b,'No host-medium mapping for this effect',dim);continue
            # Non-photographic marks and value language never silently use photographic fallback.
            if abstract:
                if domain=='material':body=medium_clause(graph['state'],e,c,body,mat,color_ok)
                body+=' Keep the existing approved mark, shape and medium language.'
            if not color_ok:body+=' Preserve existing color relationships; do not add color.'
            if domain in ('light','medium'):axis='light' if domain=='light' else 'medium';relsrc=src
            elif domain=='material' and dim=='value':axis='surface';relsrc=src
            elif domain=='filter':axis='texture';relsrc=[]
            else:axis=dim;relsrc=[]
            # Grade/tone transfer excludes physical axes; a display filter does not create sources.
            if axis in ('light','surface','medium') and not physical:hold(b,'Physical relation outside authorized path',dim);continue
            if axis=='light' and dim=='color' and not src:hold(b,'No actual source for source color design',dim);continue
            relation_id=rid_for(k,rr,src,dim)
            source_note=(' from '+', '.join(src)) if relsrc else ''
            # Only actual visible instruction goes in graph; conditions and diagnostic/source provenance remain local audit.
            # Bind only structured, authorized visible qualifiers. Notes, evidence and scientific explanation remain audit-only.
            cues=[]
            for r,f in bound_facts:
                target=regs[r]['semantic'];pred=f['predicate']
                if pred=='source-coverage' and axis=='light':
                    assigned=[x for x in f['contributions'] if x['region']==r and x['source'] in relsrc]
                    if len(assigned)==1:cues.append(f'On {target}, only {assigned[0]["source"]} reaches the region among the selected sources; no invented overlap.')
                    cues.append(f'On {target}, '+', '.join(x['source']+' '+x['role'] for x in assigned)+'.')
                if pred in PATH_GATES and axis in ('light','medium'):
                    carrier=known_material(f['carrier_region'],strict=True);carrier_name=E[carrier['entry']]['name_en']
                    cues.append(f'On {target}, constrain the {f["path_kind"]} light path to the specified carrier {regs[f["carrier_region"]]["semantic"]} (authored {carrier_name}).')
                if pred=='medium-extent' and axis=='medium':cues.append(f'On {target}, keep the medium distribution {f["distribution"]}.')
                if pred=='state-coverage' and axis=='surface':cues.append(f'On {target}, keep the surface-state coverage {f["distribution"]}.')
            instruction=f'For {names} only{source_note}: {body}'+(' '+' '.join(cues) if cues else '')
            review=f'Inspect {names} and its neighbors: {body} Avoid: {e["avoid"]}'
            p=add(b,e,edge(relation_id,axis,rr,relsrc,dims,instruction,review,b['priority']=='required'),e['conditions'])
            for r in rr:slot.setdefault((k,r,dim),[]).append(p)
            pending_deps.append((p,b,e,dim))
        if kind in ('identity','variant'):
            diagnostics.append({'entry':k,'region':rr[0],'evidence':b['evidence'],'mechanisms':mat(e,'mechanisms'),'layer_model':mat(e,'layers'),'scale_response':mat(e,'scale_response'),'implicit_states':mat(e,'implicit_states'),'receiver_lights':src,'specular_carrier':mat(e,'specular_carrier'),'status':'review_required'})
    # Resolve actual executable prerequisites by receiver AND source path, not by global entry presence.
    # A valid alternative is chosen after its own prerequisites have been checked; withheld alternatives cannot win by ID sort.
    pending={p['id']:(p,b,e,dim) for p,b,e,dim in pending_deps};resolved={};resolving=set()
    def choices(k,r,b,dim,material_value=False):
        rows=[p for (entry,region,d),pp in slot.items() if entry==k and region==r and (not material_value or d=='value') for p in pp]
        relevant=set(b['sources'])&set(regs[r]['sources'])
        if relevant and E[k]['domain'] in ('light','medium','material'):
            rows=[p for p in rows if relevant<=set(p['relation']['sources'])]
        return sorted(rows,key=lambda p:(p['relation']['dimensions'][0]!=dim,p['id']))
    def resolve_candidate(pid):
        if pid in resolved:return resolved[pid]
        require(pid not in resolving,'E_COMPILED_DEPENDENCY_CYCLE');resolving.add(pid)
        p,b,e,dim=pending[pid];deps=set();missing=[]
        for r in b['regions']:
            req=list(e['requires'])
            groups=[list(a) for a in e['requires_any']]
            if e['kind']=='state':
                substrate=known_material(r)
                if substrate:groups.append([substrate['entry']])
                else:missing.append('confirmed substrate@'+r)
            for group in [[k] for k in req]+groups:
                options=[]
                for k in group:
                    options+=choices(k,r,b,dim,e['kind']=='state' and E[k]['kind'] in ('identity','variant'))
                chosen=next((q for q in sorted(options,key=lambda q:q['id']) if resolve_candidate(q['id'])),None)
                if chosen:deps.add(chosen['id'])
                else:missing.append('|'.join(group)+'@'+r)
        resolving.remove(pid)
        if missing:
            hold(b,'Executable same-receiver/source prerequisite unavailable: '+', '.join(missing),dim)
            resolved[pid]=False;return False
        p['requires']=sorted(deps);resolved[pid]=True;return True
    for pid in pending:resolve_candidate(pid)
    proposals=[p for p in proposals if resolved[p['id']]];slot={k:[p for p in pp if resolved[p['id']]] for k,pp in slot.items()}
    # Same receiver appearance + material: add one concise optional coupling per dimension, with explicit approval dependencies.
    for r in sorted(per):
        m=known_material(r)
        if not m:continue
        me=E[m['entry']];mechs=set(mat(me,'mechanisms'));channel='transmitted/body values and surface reflection' if 'transmission' in mechs else 'body values and actual surface reflection' if 'specular' in mechs else 'body values and diffuse receiving-plane contrast'
        for d in ('value','color'):
            mps=slot.get((m['entry'],r,d),[]);ap=[p for (k,rr,dim),pp in slot.items() if rr==r and dim==d and E[k]['domain']=='appearance' for p in pp]
            if not mps or not ap:continue
            deps=sorted({*[p['id'] for p in mps],*[p['id'] for p in ap]});entries=sorted({m['entry'],*[p['entries'][0] for p in ap]})
            phrase=f'On {regs[r]["semantic"]}, express the assigned {d} relationship through its existing {channel}; preserve neighboring material distinctions.'
            if abstract:
                mc=next((c for c in me['clauses'] if c['dimension']==d),None)
                if mc:phrase=f'On {regs[r]["semantic"]}, '+medium_clause(graph['state'],me,mc,mc['abstract'] if color_ok else mc['abstract_locked'],mat,color_ok)
            if not color_ok:phrase+=' Preserve existing color relationships; do not add color.'
            k=rid_for('coupling:'+m['entry'],[r],[],d);p={'id':k,'entries':entries,'basis':'Same confirmed receiver with explicitly selected appearance and material relations.','condition':me['conditions'],'avoid':me['avoid'],'repair':me['repair'],'source_ids':source_ids(me),'requires':deps,'relation':edge(k,d,[r],[],[d],phrase,'Check the same-region response and neighboring distinctions.',False)}
            proposals.append(p);couplings.append({'region':r,'entries':entries,'dimension':d,'relation':k})
    for a in graph['anchors']:
        r=a['region'];m=known_material(r);status='review_required';note='Verify source/view/receiver geometry, connected highlight and neighbors.'
        if not m:status='unresolved';note='No confirmed material binding; do not invent a carrier.'
        else:
            e=E[m['entry']];states=set(mat(e,'implicit_states'))|{b['entry'] for b in per[r] if E[b['entry']]['kind']=='state' and b['evidence'] in CONFIRMED}
            if a['mechanism']=='specular' and (mat(e,'specular_carrier')=='weak' or 'material.state.matte' in states):
                status='weak_carrier';note='Weak carrier: keep actual material and finish; use an existing permitted carrier or unresolved relation.'
                if states&{'material.state.wet','material.state.oiled','material.state.coated','material.state.polished'}:status='conditional_state_review';note='Existing layer may change response; verify coverage and geometry, not automatic strong highlight.'
            elif a['mechanism']=='transmitted' and 'transmission' not in mat(e,'mechanisms'):status='mechanism_mismatch';note='Confirmed identity does not establish required transmission.'
            elif a['mechanism']=='emissive':status='emission_unconfirmed';note='Material alone does not establish emission; actual authorized emitter required.'
        anchors.append({'anchor':a['id'],'region':r,'status':status,'mechanism':a['mechanism'],'review':note})
    proposals.sort(key=lambda x:x['id']);newids={p['id'] for p in proposals};require(len(proposals)==len(newids) and len(proposals)<=240,'E_PROPOSAL_IDS_OR_LIMIT');require(not newids&{r['id'] for r in graph['relations']},'E_RELATION_ID_COLLISION')
    result={'version':VERSION,'status':'blocked' if blocked else 'semantic_review_required','base_graph_sha256':digest(graph),'catalog_sha256':cat['sha256'],'selection':s,'candidates':proposals,'withheld':withheld,'blockers':blocked,'material_diagnostics':diagnostics,'review_evidence':s['reference_evidence'],'couplings':couplings,'anchor_diagnostics':anchors,'limits':['Knowledge candidates are conditional design relations, not image measurements.','No physical parameter recovery, filter application, provider execution or visual acceptance.']}
    result['proposal_sha256']=digest(result);return result


def apply(graph,selection,approval,db=DB):
    p=propose(graph,selection,db);require(p['status']!='blocked','E_REQUIRED_BLOCKED: reconcile permissions/conditions/evidence')
    require(isinstance(approval,dict) and set(approval)=={'proposal_sha256','approved_ids','semantic_review'},'E_APPROVAL_FIELDS')
    require(approval['proposal_sha256']==p['proposal_sha256'],'E_STALE_APPROVAL');require(approval['semantic_review']=='reviewed_against_current_user_host_and_graph','E_SEMANTIC_REVIEW')
    candidates={x['id']:x for x in p['candidates']};valid_ids(approval['approved_ids'],candidates,'approval IDs',1);accepted=set(approval['approved_ids'])
    require({x['id'] for x in p['candidates'] if x['relation']['critical']}<=accepted,'E_REQUIRED_OMITTED')
    for k in accepted:require(set(candidates[k]['requires'])<=accepted,'E_PREREQUISITE_APPROVAL: '+k)
    g=copy.deepcopy(graph);chosen=[x for x in p['candidates'] if x['id'] in accepted];prerequisites={d for x in chosen for d in x['requires']}
    # Approved prerequisite cannot silently disappear in the independent model compiler.
    # Approving a dependent promotes its prerequisites to required graph obligations.
    rels=copy.deepcopy([x['relation'] for x in chosen])
    for r in rels:
        if r['id'] in prerequisites:r['critical']=True
    g['relations']+=rels;g['knowledge_refs']={'version':VERSION,'base_graph_sha256':p['base_graph_sha256'],'catalog_sha256':p['catalog_sha256'],'selection':p['selection'],'approval':copy.deepcopy(approval),'relation_ids':[x['id'] for x in chosen]};return g


def validate_enriched(g,db=DB):
    k=g['knowledge_refs'];require(isinstance(k,dict) and set(k)=={'version','base_graph_sha256','catalog_sha256','selection','approval','relation_ids'} and k['version']==VERSION,'E_KNOWLEDGE_REFS')
    valid_ids(k['relation_ids'],{r['id'] for r in g['relations']},'knowledge relation IDs',1)
    base=copy.deepcopy(g);base.pop('knowledge_refs');base['relations']=[r for r in base['relations'] if r['id'] not in k['relation_ids']]
    require(digest(base)==k['base_graph_sha256'],'E_BASE_GRAPH_CHANGED: re-resolve and approve');require(digest(apply(base,k['selection'],k['approval'],db))==digest(g),'E_ENRICHED_TAMPER: catalog, relations or approval changed');return k

def metadata(g):
    k=validate_enriched(g);base=copy.deepcopy(g);base.pop('knowledge_refs');base['relations']=[r for r in base['relations'] if r['id'] not in k['relation_ids']];p=propose(base,k['selection']);approved=set(k['relation_ids'])
    return {'version':VERSION,'catalog_sha256':p['catalog_sha256'],'proposal_sha256':p['proposal_sha256'],'bindings':[{'relation':x['id'],'entries':x['entries'],'basis':x['basis'],'knowledge_basis':x.get('knowledge_basis',''),'evidence':x.get('evidence','designed'),'source_refs':x.get('source_refs',[]),'gates':x.get('gates',[]),'condition':x['condition'],'avoid':x['avoid'],'repair':x['repair'],'source_ids':x['source_ids'],'requires':x['requires']} for x in p['candidates'] if x['id'] in approved],'withheld':p['withheld'],'unapproved_ids':[x['id'] for x in p['candidates'] if x['id'] not in approved],'couplings':[dict(x,approved=x['relation'] in approved) for x in p['couplings']],'anchor_diagnostics':p['anchor_diagnostics'],'material_diagnostics':p['material_diagnostics'],'reference_evidence':p['selection']['reference_evidence'],'facts':p['selection']['facts'],'status':'plan_only_not_visual_acceptance'}


def catalog_summary(cat):
    return {'status':'catalog_valid','version':VERSION,'sha256':cat['sha256'],'domains':{d:sum(e['domain']==d for e in cat['entries'].values()) for d in DOMAINS},'entries':len(cat['entries']),'sources':len(cat['sources']),'recipes':len(cat['recipes']),'mapped_previous_entries':len(cat['migration']),'typed_gate_entries':sum(bool(e['gates']) for e in cat['entries'].values()),'typed_gate_requirements':sum(len(e['gates']) for e in cat['entries'].values()),'semantic_links':sum(sum(len(v) for v in e['links'].values()) for e in cat['entries'].values()),'static_prerequisite_entries':sum(bool(e['requires'] or e['requires_any']) for e in cat['entries'].values()),'knowledge_roles':dict(collections.Counter(e['knowledge_role'] for e in cat['entries'].values())),'ambiguous_aliases':{n:v for n,v in cat['aliases'].items() if len(v)>1},'visual_validation':'not_performed'}


def main():
    # Keep the old error contract without advertising retired commands or opening their files.
    if len(sys.argv) > 1 and sys.argv[1] in ('resolve', 'apply'):
        print(f'Blocked: E_GRAPH_ENGINE_UNAVAILABLE: 旧命令 {sys.argv[1]} 已停用。'
              '本运行包不提供图谱编译或审核。查条目用 search / get，只读诊断用 diagnose。',
              file=sys.stderr)
        return 1

    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('validate-catalog', help='Check catalog consistency.')
    q = sub.add_parser('search', help='Find candidate entries by query and context.')
    q.add_argument('query')
    q.add_argument('--domain', choices=DOMAINS)
    q.add_argument('--medium', choices=sorted(MEDIA))
    q.add_argument('--facet')
    q.add_argument('--family')
    q.add_argument('--use', choices=['design', 'review', 'simulation'])
    q.add_argument('--stage')
    q.add_argument('--path', choices=['generate', 'edit', 'transfer', 'grade'])
    q.add_argument('--dimension', choices=sorted(DIMS), action='append', default=[])
    q.add_argument('--limit', type=int, default=8)
    q.add_argument('--summary', action='store_true')
    q.add_argument('--slot')
    q = sub.add_parser('get', help='Inspect entries by ID.')
    q.add_argument('ids', nargs='+')
    q = sub.add_parser('recipe', help='Inspect a candidate combination by ID.')
    q.add_argument('id')
    q = sub.add_parser('diagnose', help='Read-only production review; never modifies media or submits a job.')
    q.add_argument('query')
    q.add_argument('--medium', choices=sorted(MEDIA))
    q.add_argument('--scope', choices=SCOPES, default='inspect')
    q.add_argument('--evidence', action='append', default=[], help='Known checkpoint label, not a file or proof.')
    q.add_argument('--hold', action='append', default=[], help='Checked label that is adverse or inconclusive.')
    q.add_argument('--allow', action='append', default=[], choices=sorted(LOCK_LABELS))
    q.add_argument('--protect', action='append', default=[], choices=sorted(LOCK_LABELS))
    try:
        a=p.parse_args()
        if a.cmd=='validate-catalog':out=catalog_summary(load_catalog())
        elif a.cmd=='search':out=search(a.query,a.domain,a.limit,summary=a.summary,medium=a.medium,facet=a.facet,family=a.family,use=a.use,stage=a.stage,path=a.path,dimensions=a.dimension,slot=a.slot)
        elif a.cmd=='get':
            cat=load_catalog();valid_ids(a.ids,cat['entries'],'requested entries',1);out={'status':'selected_entries_not_approved','catalog_sha256':cat['sha256'],'entries':[cat['entries'][k] for k in a.ids]}
        elif a.cmd == 'diagnose':
            require(nonblank(a.query), 'E_QUERY')
            production = read_json(DB / 'production-workflows.json')
            evidence_labels = validate_production(production, load_catalog(), MEDIA, LOCK_LABELS)
            require(set(a.evidence + a.hold) <= evidence_labels, 'E_UNKNOWN_PRODUCTION_EVIDENCE')
            require(not set(a.evidence).intersection(a.hold), 'E_CONTRADICTORY_PRODUCTION_EVIDENCE')
            out = diagnose(a.query, production, medium=a.medium, scope=a.scope,
                           evidence=a.evidence, hold=a.hold, allow=a.allow, protect=a.protect)
        elif a.cmd=='recipe':
            cat=load_catalog();require(a.id in cat['recipes'],'E_RECIPE');out={'status':'candidate_recipe_not_approved','recipe':cat['recipes'][a.id],'note':'Review each constituent, choose applicable bindings, and approve resolved relations; no automatic expansion.'}
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False));return int(isinstance(out,dict) and out.get('status')=='blocked')
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e:print('Blocked: '+str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
