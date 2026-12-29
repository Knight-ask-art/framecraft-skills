#!/usr/bin/env python3
"""Neutral Light-Color Handoff 2.0 RC contract. No provider or generation calls."""
import sys
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The repository source and its standalone copies have different layouts.
SCHEMAS = (HERE if HERE.name == 'shared' else HERE.parent / 'assets') / 'handoff-v2'
PROTOCOL = 'light-color-handoff/2.0'
RECORD = 'light-color-handoff-record/2.0'
SAFE = 9007199254740991


def need(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    """RFC 8785 subset: Unicode scalar strings, safe integer numbers only.

    Decimal quantities use strings or documented integer scales. Never silently
    round IEEE numbers, normalize Unicode, or claim full RFC 8785 support.
    """
    def enc(x):
        if x is None: return 'null'
        if type(x) is bool: return 'true' if x else 'false'
        if type(x) is int:
            need(abs(x) <= SAFE, 'E_CANON_NUMBER: unsafe integer')
            return str(x)
        if type(x) is str:
            need(not any(0xD800 <= ord(c) <= 0xDFFF for c in x), 'E_CANON_UNICODE: lone surrogate')
            return json.dumps(x, ensure_ascii=False, separators=(',', ':'))
        if type(x) is list: return '[' + ','.join(enc(v) for v in x) + ']'
        if type(x) is dict:
            need(all(type(k) is str for k in x), 'E_CANON_KEY: non-string key')
            for k in x: enc(k)
            return '{' + ','.join(enc(k)+':'+enc(x[k]) for k in sorted(x, key=lambda k:k.encode('utf-16-be'))) + '}'
        raise ValueError('E_CANON_TYPE: unsupported type; use integer scales or decimal strings')
    return enc(value).encode('utf-8')


def sha(data): return 'sha256:' + hashlib.sha256(data).hexdigest()
def digest(value): return sha(canonical(value))


def seal(value, key):
    return dict(value, **{key:digest({k:v for k,v in value.items() if k != key})})


def read(path):
    def pairs(items):
        out={}
        for k,v in items:
            need(k not in out, 'E_DUPLICATE_KEY: '+k);out[k]=v
        return out
    def invalid(s): raise ValueError('E_CANON_NUMBER: unsupported number '+s)
    return json.loads(Path(path).read_text(encoding='utf-8'),object_pairs_hook=pairs,parse_float=invalid,parse_constant=invalid)


def schema(value, name):
    try:
        from jsonschema import Draft202012Validator
    except ImportError as e:
        raise ValueError('E_VALIDATOR_UNAVAILABLE: install jsonschema 4.x or perform manual review; no machine validation') from e
    canonical(value)
    validator=Draft202012Validator(read(SCHEMAS/(name+'.schema.json')))
    error=next(validator.iter_errors(value),None)
    need(error is None, 'E_SCHEMA: '+(error.message[:500] if error else ''))


def keyed(rows, label):
    result={r['id']:r for r in rows}
    need(len(result)==len(rows),'E_DUPLICATE_ID: '+label)
    return result


def causal_edges(h,rel=None):
    """Validate the declared opt-in neutral knowledge dependency extension.
    Other namespaces remain opaque. No provider syntax or capability inference.
    """
    ext=h.get('extensions',{}).get('lighting-design.causal-relations')
    if ext is None:return {}
    need(isinstance(ext,dict) and set(ext)=={'version','edges'} and ext['version']=='1.0' and isinstance(ext['edges'],list),'E_CAUSAL_EXTENSION')
    if rel is None:rel=keyed(h['relations'],'relations')
    edges={}
    for row in ext['edges']:
        need(isinstance(row,dict) and set(row)=={'dependent','prerequisites'},'E_CAUSAL_EDGE')
        k=row['dependent'];ds=row['prerequisites']
        need(isinstance(k,str) and k in rel and k not in edges,'E_CAUSAL_DEPENDENT')
        need(isinstance(ds,list) and ds and all(isinstance(x,str) and x in rel and x!=k for x in ds) and len(ds)==len(set(ds)),'E_CAUSAL_PREREQUISITE')
        need(all(rel[x]['strength']=='required' for x in ds),'E_CAUSAL_STRENGTH')
        edges[k]=ds
    done=set();active=set()
    def visit(k):
        if k in done:return
        need(k not in active,'E_CAUSAL_CYCLE');active.add(k)
        for x in edges.get(k,[]):visit(x)
        active.remove(k);done.add(k)
    for k in edges:visit(k)
    return edges

def comparison_contract(h):
    ext=h.get('extensions',{}).get('lighting-design.comparison')
    if ext is None:return None
    need(isinstance(ext,dict) and set(ext)=={'version','required','asset_id'} and ext['version']=='1.0' and ext['required'] is True,'E_COMPARISON_CONTRACT')
    a=ext['asset_id'];need(a is None or isinstance(a,str) and len(a)==71 and a.startswith('sha256:') and all(c in '0123456789abcdef' for c in a[7:]),'E_BASELINE_ASSET_ID')
    return ext


def validate_handoff(h):
    schema(h,'handoff')
    need(seal(h,'handoff_id')['handoff_id']==h['handoff_id'],'E_STALE_OR_TAMPERED: handoff')
    rel=keyed(h['relations'],'relations');ctx=keyed(h['task']['context'],'context');refs=keyed(h['references'],'references')
    obs=keyed(h.get('observations',[]),'observations')
    causal_edges(h,rel)
    comparison_contract(h)
    protected={x['target'] for x in h['scope']['protected']}
    need(len(protected)==len(h['scope']['protected']),'E_DUPLICATE_ID: protection')
    allowed=set(h['scope']['allowed_changes'])
    need(not protected&allowed,'E_SCOPE_CONFLICT: protected and allowed')
    need(not set(rel)&set(ctx) and not (set(rel)|set(ctx))&set(obs),'E_DUPLICATE_ID: relation/context/observation')
    obligations(h)  # Reserve generated lock IDs before accepting this design.
    sources=[r for r in refs.values() if r['role']=='source']
    need((h['task']['operation']!='edit' or (len(sources)==1 and sources[0]['required'])) and (h['task']['operation']!='generate' or not sources),'E_EDIT_SOURCE: one required source for edit, none for generate')
    for r in rel.values():
        dims=set(r['dimensions'])
        need(r['intent']!='preserve' or not dims,'E_SCOPE_CONFLICT: preserve changes')
        need(not dims&protected,'E_SCOPE_CONFLICT: '+r['id'])
        if h['task']['operation']=='edit': need(dims<=allowed,'E_EDIT_SCOPE: '+r['id'])
        if 'region_binding' in r: check_bbox(r['region_binding'],refs)
    for r in refs.values():
        if 'binding' in r:
            need(r['role']=='guidance','E_SPATIAL_ROLE')
            check_bbox(r['binding'],refs)
    return {'status':'design_valid','handoff_id':h['handoff_id'],'semantic_review_required':True,'execution_performed':False}


def check_bbox(box,refs):
    x,y,w,h=box['rect'];need(w>0 and h>0 and x+w<=10000 and y+h<=10000,'E_REGION_BOUNDS')
    need(box['frame_asset_id'] in {r['asset_id'] for r in refs.values()},'E_REGION_FRAME_UNBOUND')


def validate_record(h,r,kind,compiler=None):
    schema(r,'record');need(r['kind']==kind,'E_RECORD_KIND: '+kind)
    need(seal(r,'record_id')['record_id']==r['record_id'],'E_STALE_OR_TAMPERED: record')
    need(r['handoff_id']==h['handoff_id'],'E_STALE_HANDOFF')
    need(r['compiler_id'] not in ('lighting-design','lighting-color',h['scope']['owner']),'E_OWNER: compiler must be independent')
    if compiler is not None: need(r['compiler_id']==compiler,'E_COMPILER_MISMATCH')


def check_assets(h,paths):
    """Optional caller-supplied local bytes, not proof of remote use. Never fetch locators."""
    validate_handoff(h);refs=keyed(h['references'],'references')
    need(set(paths)<=set(refs),'E_UNKNOWN_ASSET')
    verified=[]
    for rid,path in paths.items():
        need(refs[rid]['asset_id'] is not None,'E_ASSET_ID_UNKNOWN: '+rid)
        need(sha(Path(path).read_bytes())==refs[rid]['asset_id'],'E_ASSET_CHANGED: '+rid)
        verified.append(rid)
    return {'local_bytes_verified':sorted(verified),'actual_reference_consumption_verified':False}


def obligations(h):
    result={r['id']:r['strength'] for r in h['relations']}
    result.update({r['id']:'required' for r in h['task']['context']})
    for p in h['scope']['protected']:
        key='lock:'+p['target'];need(key not in result,'E_DUPLICATE_ID: '+key);result[key]='required'
    return result


def check_compile(h,offer,receipt,text=None,asset_paths=None):
    validate_handoff(h);validate_record(h,offer,'capability');validate_record(h,receipt,'compile',offer['compiler_id'])
    need(receipt['capability_id']==offer['record_id'],'E_STALE_CAPABILITY')
    caps=offer['capabilities'];obs=obligations(h);maps=keyed(receipt['mappings'],'mappings')
    need(set(maps)<=set(obs),'E_UNKNOWN_OBLIGATION')
    refs=keyed(h['references'],'references');bindings=keyed(receipt['references'],'reference plan')
    need(set(bindings)<=set(refs),'E_UNKNOWN_REFERENCE')
    protected={p['target'] for p in h['scope']['protected']};changes=set(receipt['declared_changes'])
    need(not changes&protected,'E_SCOPE_CONFLICT: compiler declares protected changes')
    if h['task']['operation']=='edit': need(changes<=set(h['scope']['allowed_changes']),'E_EDIT_SCOPE: compiler')
    blockers=[];warnings=[]
    review=receipt['semantic_review']
    need(review['status']=='pending' or (isinstance(review['reviewer'],str) and review['reviewer'].strip()),'E_SEMANTIC_REVIEWER_MISSING')
    if review['status']=='rejected': blockers.append('semantic review rejected')
    if h['task']['operation']=='analysis': blockers.append('analysis only; no generation')
    if caps['text'] is not True: blockers.append('text input unavailable or unknown')
    if h['task']['operation']=='edit' and caps['edit_source'] is not True: blockers.append('edit source unavailable or unknown')
    if text is not None:
        need(receipt['compiled_text_digest']==sha(text.encode('utf-8')),'E_COMPILED_TEXT_CHANGED')
        if h['task']['scene_only']:
            need(not any(token in text for token in (PROTOCOL,RECORD,'\"handoff_id\":','\"record_id\":','proposal_sha256','catalog_sha256','graph_sha256','lighting-design.causal-relations','lighting-design.comparison')),'E_CONTROL_PLANE_LEAK')
    elif receipt['status']=='compiled': blockers.append('compiled text not supplied')
    excerpt_groups={}
    for oid,strength in obs.items():
        m=maps.get(oid)
        if m is None or m['disposition']!='mapped' or m['support'] not in ('native','translated'):
            (blockers if strength=='required' else warnings).append('obligation not fully mapped: '+oid)
        if m is not None:
            if m['disposition']=='mapped':
                need(m['support'] in ('native','translated') and m['method']!='none','E_MAPPING_FALSE_CLAIM: '+oid)
                if m['method'] in ('text','constraint'):
                    need(m['excerpt'] is not None and m['excerpt'].strip(),'E_MAPPING_NO_EXCERPT: '+oid)
                    if text is not None: need(m['excerpt'] in text,'E_MAPPING_EXCERPT_ABSENT: '+oid)
                    if strength=='required':excerpt_groups.setdefault(m['excerpt'].strip(),[]).append(oid)
            if m['method'] in ('reference','edit_source','mask','regional_guidance') and m['disposition']=='mapped':
                cap={'reference':'image_reference','edit_source':'edit_source','mask':'mask','regional_guidance':'regional_guidance'}[m['method']]
                if caps[cap] is not True: blockers.append('mapping capability unavailable: '+oid)
                need(bool(m['reference_ids']),'E_MAPPING_REFERENCE_MISSING: '+oid)
                for rid in m['reference_ids']:
                    b=bindings.get(rid)
                    need(b is not None and b['disposition']=='mapped' and b['method']==m['method'],'E_MAPPING_REFERENCE_UNBOUND: '+oid+' / '+rid)
            elif m['reference_ids']:
                need(set(m['reference_ids'])<=set(refs),'E_UNKNOWN_REFERENCE: '+oid)
    if text is not None and any(len(ids)>1 and excerpt==text.strip() for excerpt,ids in excerpt_groups.items()):
        warnings.append('One undifferentiated excerpt claims multiple required obligations; independent semantic review must identify distinct coverage.')
        if review['status']=='accepted':blockers.append('undifferentiated all-text semantic mapping')
    for r in h['relations']:
        m=maps.get(r['id'])
        if h['task']['operation']=='edit' and m and m['disposition']=='mapped':
            need(set(r['dimensions'])<=changes,'E_UNDECLARED_EDIT_DIMENSION: '+r['id'])
        if 'region_binding' in r:
            if not m or m['disposition']!='mapped' or m['support']!='native' or m['method'] not in ('mask','regional_guidance'):
                (blockers if r['strength']=='required' else warnings).append('regional binding not natively mapped: '+r['id'])
            elif not any(refs[x].get('binding')==r['region_binding'] for x in m['reference_ids'] if x in refs):
                blockers.append('regional binding does not match declared guidance asset: '+r['id'])
        for c in r['requires']:
            m=maps.get(r['id'])
            ok=caps[c] is True and m is not None and m['support']=='native' and m['disposition']=='mapped'
            if ok:
                bound=[refs[x] for x in m['reference_ids'] if x in refs and x in bindings and bindings[x]['support']=='native' and bindings[x]['disposition']=='mapped']
                if c=='text':ok=m['method'] in ('text','constraint') and bool(m['excerpt'])
                elif c=='image_reference':ok=m['method']=='reference' and bool(bound)
                elif c=='edit_source':ok=m['method']=='edit_source' and any(x['role']=='source' for x in bound)
                elif c in ('mask','regional_guidance'):
                    methods=(c,)
                    ok=m['method'] in methods and 'region_binding' in r and any(x['role']=='guidance' and x.get('binding')==r['region_binding'] and x['asset_id'] for x in bound)
                elif c=='multiple_references':ok=len({x['asset_id'] for x in bound if x['asset_id']})>=2
                elif c=='reference_roles_native':ok=m['method'] in ('reference','edit_source','mask','regional_guidance') and bool(bound)
                elif c in ('exact_color_values','exact_locality'):ok=False # current receipt has no proof of exact numeric or pixel-local operation
                else:ok=False
            if not ok:(blockers if r['strength']=='required' else warnings).append('native capability '+c+' missing actual method/asset/structured evidence: '+r['id'])
    for dependent,prerequisites in causal_edges(h).items():
        m=maps.get(dependent)
        if m and m['disposition']=='mapped':
            for dep in prerequisites:
                p=maps.get(dep)
                if not p or p['disposition']!='mapped' or p['support'] not in ('native','translated'):
                    blockers.append('mapped dependent lacks mapped prerequisite: '+dependent+' / '+dep)
    native_refs=[]
    for rid,r in refs.items():
        b=bindings.get(rid);hard=r['required'];issues=blockers if hard else warnings
        if b is None: issues.append('unmapped reference: '+rid);continue
        need(b['role']==r['role'] and b['asset_id']==r['asset_id'],'E_REFERENCE_REPURPOSED_OR_CHANGED: '+rid)
        if b['disposition']!='mapped' or b['support'] not in ('native','translated'):
            issues.append('reference degraded or omitted: '+rid);continue
        if r['asset_id'] is None: blockers.append('mapped asset hash unknown: '+rid)
        if b['method'] not in ('reference','edit_source','mask','regional_guidance'):
            blockers.append('mapped reference not planned as input: '+rid);continue
        expected_method='edit_source' if r['role']=='source' else None
        if expected_method and b['method']!=expected_method: blockers.append('source role must be actual edit source: '+rid)
        if r['role']!='source' and b['method']=='edit_source': raise ValueError('E_REFERENCE_REPURPOSED: '+rid)
        cap={'reference':'image_reference','edit_source':'edit_source','mask':'mask','regional_guidance':'regional_guidance'}[b['method']]
        if caps[cap] is not True: blockers.append('mapped reference input capability unavailable: '+rid)
        if 'binding' in r and (b['method'] not in ('mask','regional_guidance') or b['support']!='native'): blockers.append('spatial reference not natively mapped: '+rid)
        if b['method'] in ('mask','regional_guidance') and (r['role']!='guidance' or 'binding' not in r or b['support']!='native'):blockers.append('native guidance needs a spatially bound guidance asset: '+rid)
        if r['requires_native_role'] and (b['support']!='native' or caps['reference_roles_native'] is not True): blockers.append('native reference role unavailable: '+rid)
        if not r['requires_native_role'] and b['support']=='native' and r['role']!='source' and caps['reference_roles_native'] is not True: raise ValueError('E_FALSE_NATIVE_ROLE: '+rid)
        native_refs.append(rid)
    if len({refs[x]['asset_id'] for x in native_refs})>1 and caps['multiple_references'] is not True: blockers.append('multiple image inputs unavailable or unknown')
    if any(m['method'] in ('reference','edit_source','mask','regional_guidance') and m['disposition']=='mapped' for m in maps.values()) and not native_refs:
        blockers.append('non-text mapping has no declared reference input')
    local=check_assets(h,asset_paths or {})['local_bytes_verified']
    if receipt['status']=='compiled': need(not blockers,'E_COMPILE_BLOCKED: '+'; '.join(blockers))
    return {'status':'compiled_declarations_checked' if receipt['status']=='compiled' else 'blocked','blockers':blockers,'warnings':warnings,'local_bytes_verified':local,'semantic_review_required':review['status']!='accepted','semantic_review_declared':review['status'],'actual_input_verified':False,'executed':False,'visual_validation':'not_performed'}


def check_execution(h,offer,comp,execution,text=None,asset_paths=None):
    check_compile(h,offer,comp,text,asset_paths);validate_record(h,execution,'execution',comp['compiler_id'])
    need(execution['compile_id']==comp['record_id'],'E_STALE_COMPILE')
    need(comp['status']=='compiled' or execution['status']=='not_submitted','E_EXECUTION_WITH_BLOCKED_PLAN')
    need(execution['interface']==offer['interface'] and execution['model']==offer['model'] and (offer['model_version'] is None or execution['model_version']==offer['model_version']),'E_INTERFACE_OR_MODEL_CHANGED')
    if execution['status']!='not_submitted':
        need(comp['semantic_review']['status']=='accepted','E_SEMANTIC_REVIEW_REQUIRED')
        need(execution['authorization']=='user_authorized','E_AUTHORIZATION_REQUIRED')
    levels={'unverifiable':0,'partial':1,'full':2};need(levels[execution['request_trace']]<=levels[offer['trace']],'E_TRACE_OVERCLAIM')
    expected={r['id']:(r['role'],r['asset_id']) for r in comp['references'] if r['disposition']=='mapped' and r['method'] in ('reference','edit_source','mask','regional_guidance')}
    actual={r['id']:(r['role'],r['asset_id']) for r in execution['submitted_references']}
    need(len(actual)==len(execution['submitted_references']) and all(expected.get(k)==v for k,v in actual.items()),'E_EXECUTION_REFERENCE_CHANGED')
    if execution['status']=='returned': need(execution['output_asset_id'] is not None,'E_OUTPUT_MISSING')
    else: need(execution['output_asset_id'] is None,'E_FALSE_OUTPUT')
    if execution['status']=='not_submitted': need(not actual and execution['submitted_text_digest'] is None and execution['request_trace']=='unverifiable','E_NOT_SUBMITTED_CLAIM')
    trace = execution['request_trace']
    submitted = execution['submitted_text_digest']
    if trace in ('partial', 'full'):
        need((execution['request_evidence'] or '').strip(), 'E_TRACE_EVIDENCE_MISSING')
        # A partial trace can omit data, but what is known must match the plan.
        if trace == 'full' or submitted is not None:
            need(submitted == comp['compiled_text_digest'], 'E_EXECUTION_INPUT_MISMATCH')
        if trace == 'full':
            need(actual == expected, 'E_EXECUTION_INPUT_MISMATCH')
    else:
        need(submitted is None and not actual, 'E_UNVERIFIABLE_INPUT_CLAIM')
    return {'status':'execution_declaration_checked','trace':execution['request_trace'],'controlled_candidate':execution['status']=='returned' and execution['request_trace']=='full','provider_receipt_verified':False,'visual_validation':'not_performed'}


def verify_visual_image(path, label):
    # Check dimensions before decoding pixels. Verification alone does not
    # guarantee that the image can be decoded (e.g. a truncated JPEG).
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError(label + ': ' + str(exc)) from exc
    try:
        with Image.open(path) as im:
            need(im.width * im.height <= 40_000_000, 'unsupported image size')
            im.verify()
        with Image.open(path) as im:
            need(im.width * im.height <= 40_000_000, 'unsupported image size')
            im.load()
    except (Image.DecompressionBombError, OSError, ValueError) as exc:
        raise ValueError(label + ': ' + str(exc)) from exc


def check_visual(h,offer,comp,execution,review,text=None,output_path=None,asset_paths=None,expected_baseline_id=None,baseline_path=None):
    ex=check_execution(h,offer,comp,execution,text,asset_paths);validate_record(h,review,'visual',comp['compiler_id'])
    need(execution['status']=='returned' and review['execution_id']==execution['record_id'] and review['output_asset_id']==execution['output_asset_id'],'E_VISUAL_OUTPUT_MISMATCH')
    rel=keyed(review['relations'],'visual relations');prot=keyed(review['protections'],'visual protections')
    required={r['id'] for r in h['relations'] if r['strength']=='required'};allrel={r['id'] for r in h['relations']}
    need(set(rel)==allrel and set(prot)=={'lock:'+r['target'] for r in h['scope']['protected']},'E_VISUAL_REVIEW_INCOMPLETE')
    if output_path is not None:
        need(sha(Path(output_path).read_bytes())==review['output_asset_id'],'E_OUTPUT_BYTES_CHANGED')
        verify_visual_image(output_path, 'E_OUTPUT_IMAGE_UNVERIFIABLE')
    passed=all(rel[r]['status']=='pass' for r in required) and all(p['status']=='pass' for p in prot.values())
    baseline=review['baseline']
    comparison=comparison_contract(h);baseline_verified=False
    if comparison:
        sealed=comparison['asset_id']
        need(sealed is not None,'E_BASELINE_UNBOUND: rebuild handoff with explicit baseline bytes before visual review')
        need(expected_baseline_id is None or expected_baseline_id==sealed,'E_BASELINE_MISMATCH')
        expected_baseline_id=sealed
    if expected_baseline_id is not None: need(baseline is not None and baseline['asset_id']==expected_baseline_id,'E_BASELINE_MISMATCH')
    if baseline_path is not None:
        need(baseline is not None and sha(Path(baseline_path).read_bytes())==baseline['asset_id'],'E_BASELINE_BYTES_CHANGED')
        verify_visual_image(baseline_path, 'E_BASELINE_IMAGE_UNVERIFIABLE')
        baseline_verified=True
    no_regression=baseline is None or baseline['comparison'] in ('better','equal')
    baseline_eligible=not comparison or baseline_verified
    return {'status':'visual_declaration_checked','required_and_protections_declared_pass':passed,'no_regression_declared':no_regression if baseline is not None else None,'output_bytes_verified':output_path is not None,'provider_receipt_verified':False,'baseline_bytes_verified':baseline_verified,'eligible_for_coordinator_review':baseline_eligible and passed and no_regression and review['user_acceptance']=='accepted' and output_path is not None and ex['controlled_candidate'],'automatic_promotion':False,'note':'Declarations are not independent visual or provider verification.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    for name,n in [('validate',1),('check-compile',3),('check-execution',4),('check-visual',5)]:
        q=s.add_parser(name);q.add_argument('files',nargs=n,type=Path)
        if n>=3:
            q.add_argument('--text',type=Path);q.add_argument('--assets',type=Path)
        if n==5:
            q.add_argument('--output',type=Path);q.add_argument('--baseline-id');q.add_argument('--baseline',type=Path)
    try:
        a=p.parse_args();vals=[read(f) for f in a.files];t=a.text.read_bytes().decode('utf-8') if getattr(a,'text',None) else None
        paths=None
        if getattr(a, 'assets', None) is not None:
            paths=read(a.assets)
            need(isinstance(paths, dict) and all(isinstance(v, str) and v.strip() for v in paths.values()),
                 'E_ASSET_MAP: expected an object mapping reference IDs to local file paths')
        if a.cmd=='validate':result=validate_handoff(*vals)
        elif a.cmd=='check-compile':result=check_compile(*vals,text=t,asset_paths=paths)
        elif a.cmd=='check-execution':result=check_execution(*vals,text=t,asset_paths=paths)
        else:result=check_visual(*vals,text=t,output_path=a.output,asset_paths=paths,expected_baseline_id=a.baseline_id,baseline_path=a.baseline)
        print(json.dumps(result,ensure_ascii=False,indent=2));return int(result.get('status')=='blocked')
    except (ValueError,TypeError,KeyError,OSError) as e:p.exit(2,'Blocked: '+str(e)+'\n')

if __name__=='__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    raise SystemExit(main())
