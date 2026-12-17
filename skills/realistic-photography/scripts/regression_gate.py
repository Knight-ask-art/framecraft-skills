"""Review a photography regression record against the original and baseline.
Checks candidate evidence and reviewer decisions; does not generate images
or replace visual review. Use --self-test alone to run the built-in tests.
"""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import json,unittest,re,hashlib,tempfile
from pathlib import Path
from media_check import inspect_image

DIMS = 'protection overall subject geometry light material imaging color'.split()
GATES = [f'G{i}' for i in range(7)]
STATES = {'improved','same','regressed','unknown','not_applicable'}
GSTATE = {'pass','fail','unknown','not_applicable'}
FIXED_RAIN_SHA = '40a5d138a4450e3a6c8080791b982556ade7ff5088a1405ce574e0f9ac1a65ad'
SOURCE_FIELDS = ('reference_source','identity_anchor','edit_source')

def valid_comparison(c):
    return isinstance(c,dict) and set(c)==set(DIMS) and all(
        isinstance(v,dict) and isinstance(v.get('state'),str) and v['state'] in STATES
        and isinstance(v.get('evidence'),str) for v in c.values())

def nonblank(x): return isinstance(x,str) and bool(x.strip())

def evidence_keys(evidence):
    return ('original','baseline','candidate') + tuple(k for k in SOURCE_FIELDS if k in evidence)

def bound_source_key(track, evidence):
    if track=='reference_generate':
        return next(k for k in ('reference_source','identity_anchor','baseline') if k in evidence)
    if track in ('edit','pixel_adjustment'):
        return 'edit_source' if 'edit_source' in evidence else 'baseline'
    return None

def verified_record(r, *, require_improvement=True):
    # This checks the record structure and internal consistency, NOT whether assertions are true.
    if not nonblank(r.get('case_id')): return False
    evidence=r.get('media_evidence',{})
    if not isinstance(evidence,dict): return False
    for k in evidence_keys(evidence):
        v=evidence.get(k,{})
        if not isinstance(v,dict) or not all(nonblank(v.get(x)) for x in ('id','sha256','observation')): return False
        if not re.fullmatch(r'[a-f0-9]{64}',v['sha256']): return False
        if k in SOURCE_FIELDS and not nonblank(v.get('path')): return False
    if any(evidence['candidate'][k]==evidence[x][k] for x in ('original','baseline') for k in ('id','sha256')): return False
    if r['case_id']=='rain-night-selfie' and evidence['original']['sha256']!=FIXED_RAIN_SHA: return False
    if evidence['original']['id']==evidence['baseline']['id'] and evidence['original']['sha256']!=evidence['baseline']['sha256']: return False
    # A separate O comparison is mandatory after B changes. Never ignore
    # explicit original evidence, even when O and B share the same bytes.
    if evidence['original']['sha256']!=evidence['baseline']['sha256'] or 'original_comparisons' in r:
        original=r.get('original_comparisons')
        if not valid_comparison(original): return False
        if any(v['state'] in ('regressed','unknown') or not v['evidence'].strip() for v in original.values()): return False
        if any(original[k]['state']=='not_applicable' for k in ('protection','overall')): return False
        if r['case_id']=='rain-night-selfie' and any(v['state']=='not_applicable' for v in original.values()): return False
        if any(v['state']=='not_applicable' and r['comparisons'][k]['state']!='not_applicable' for k,v in original.items()): return False
    ex=r.get('execution',{})
    if not isinstance(ex,dict) or not all(nonblank(ex.get(k)) for k in ('tool','output_evidence','source_mode')): return False
    kind={'generate':'generated','reference_generate':'generated','edit':'generative_edit','pixel_adjustment':'pixel_adjustment'}[r['track']]
    if ex.get('kind')!=kind: return False
    if ex.get('source_mode') not in ('none','reference','strict_edit'): return False
    if r['track']=='generate' and (ex.get('source_id') is not None or ex.get('binding_evidence') is not None): return False
    if r['track']=='generate' and (ex['source_mode']!='none' or ex.get('postprocessed') is not False): return False
    source_key=bound_source_key(r['track'],evidence)
    expected_source=evidence[source_key]['id'] if source_key is not None else None
    if r['track']=='reference_generate' and (ex['source_mode']!='reference' or not r['source_bound'] or not nonblank(ex.get('binding_evidence')) or ex.get('source_id')!=expected_source or ex.get('postprocessed') is not False): return False
    if r['track']=='edit' and (ex['source_mode']!='strict_edit' or not nonblank(ex.get('binding_evidence')) or ex.get('source_id')!=expected_source or ex.get('postprocessed') is not False): return False
    if r['track']=='pixel_adjustment' and (ex['source_mode']!='strict_edit' or not r['source_bound'] or not nonblank(ex.get('binding_evidence')) or ex.get('source_id')!=expected_source): return False
    if ex['source_mode']=='none' and r['source_bound']: return False
    if r.get('autonomous_test') is True:
        iso=ex.get('test_isolation',{})
        if not isinstance(iso,dict) or not all(iso.get(k) is True for k in ('explicit_inputs_only','private_review','zero_extra_cost_verified')) or not nonblank(iso.get('evidence')): return False
        allowed,actual=iso.get('allowed_source_ids'),iso.get('submitted_source_ids')
        if not isinstance(allowed,list) or not isinstance(actual,list) or not all(nonblank(x) for x in allowed+actual) or len(set(actual))!=len(actual) or any(x not in allowed for x in actual): return False
        if actual!=([] if r['track']=='generate' else [ex['source_id']]): return False
    c=r['comparisons']
    target=r.get('target_dimension')
    if not isinstance(target,str) or target not in c: return False
    if require_improvement and c[target]['state']!='improved': return False
    ge=r.get('gate_evidence',{})
    if not isinstance(ge,dict) or set(ge)!=set(GATES) or not all(nonblank(v) for v in ge.values()): return False
    refs=r.get('real_references',[])
    if not isinstance(refs,list) or not refs: return False
    if any(not isinstance(v,dict) or not all(nonblank(v.get(k)) for k in ('url','scope','observation','limitations')) or not v['url'].startswith(('https://','http://')) or v.get('viewed') is not True for v in refs): return False
    return valid_exemptions(r)

def valid_exemptions(r):
    # Fixed regression is mandatory in every dimension. Generic cases can mark N/A only with reason.
    c,g=r['comparisons'],r['gates']
    na=[k for k,v in c.items() if v['state']=='not_applicable']+[k for k,v in g.items() if v=='not_applicable']
    if any(k in na for k in ('G0','G5','G6','protection','overall')): return False
    if r.get('case_id')=='rain-night-selfie' and na: return False
    reasons=r.get('na_reasons',{})
    if not isinstance(reasons,dict) or any(not nonblank(reasons.get(k)) for k in na): return False
    return True

def decide_record(r):
    def out(status, why, visual=False, technical=False):
        return {'status':status,'reason':why,'technical_candidate_pass':technical,'technical_independent_generation_pass':technical and r.get('track')=='generate','visual_pass':visual,'independent_generation_pass':visual and r.get('track')=='generate','update_baseline':status=='promote','change_path':r.get('same_root_failures',0)>=2}
    if not isinstance(r,dict): raise ValueError('review record must be a JSON object')
    if r.get('track') not in ('edit','generate','reference_generate','pixel_adjustment'): raise ValueError('invalid track')
    for k in ('baseline_available','candidate_visible','source_bound','edit_supported','target_improved'):
        if type(r.get(k)) is not bool: raise ValueError('invalid boolean: '+k)
    if r.get('user_feedback') not in ('accepted','rejected','pending'): raise ValueError('invalid user_feedback')
    if type(r.get('same_root_failures')) is not int or r['same_root_failures']<0: raise ValueError('invalid failures')
    c,g=r.get('comparisons',{}),r.get('gates',{})
    if not valid_comparison(c): raise ValueError('invalid comparisons: expected eight dimensions with state and evidence')
    if not isinstance(g,dict) or set(g)!=set(GATES) or not all(isinstance(v,str) and v in GSTATE for v in g.values()):
        raise ValueError('invalid gates: expected G0 through G6 with valid states')
    if r['user_feedback']=='rejected': return out('reject','user rejection')
    if r['track']=='edit' and not (r['source_bound'] and r['edit_supported']): return out('blocked','unverified edit binding or capability')
    if any(x['state']=='regressed' for x in c.values()) or g['G0']=='fail': return out('reject','regression or contract failure')
    oc=r.get('original_comparisons')
    if valid_comparison(oc) and any(x['state']=='regressed' for x in oc.values()): return out('reject','regression against immutable original')
    if any(v=='fail' for v in g.values()): return out('reject','absolute gate failure; keep baseline')
    if not (r['baseline_available'] and r['candidate_visible']): return out('hold','missing visible candidate or baseline')
    if any(x['state']=='unknown' or not x['evidence'].strip() for x in c.values()) or any(c[k]['state']=='not_applicable' for k in ('protection','overall')): return out('hold','unknown comparison or missing evidence')
    if any(v=='unknown' for v in g.values()): return out('hold','absolute gate unknown; keep baseline')
    improved=r['target_improved'] and any(x['state']=='improved' for x in c.values())
    # An old comparison-only tie needs no files. Declared evidence, including a
    # separate comparison against O after B changed, cannot be skipped on a tie.
    if improved or 'media_evidence' in r or 'original_comparisons' in r or r.get('case_id')=='rain-night-selfie':
        if not verified_record(r,require_improvement=improved): return out('hold','missing or inconsistent execution evidence; keep baseline')
    elif not valid_exemptions(r):
        return out('hold','invalid or unexplained exemption; keep baseline')
    if not improved: return out('keep_baseline','no evidenced improvement')
    technical=True
    if r['user_feedback']!='accepted': return out('candidate','user review pending; technical result is separate',technical=technical)
    return out('promote','non-regressing accepted candidate; absolute gates evaluated separately',visual=technical,technical=technical)

def verify_files(r, root):
    # Resolve only explicitly supplied, authorized evidence files under a single directory.
    # A matching hash proves byte identity only, not truth of visual judgments or origin.
    if root is None: return False,'no evidence directory'
    try:
        evidence=r['media_evidence']
        images={k:inspect_image(root,evidence[k],ignore_hidden_rgb=True) for k in evidence_keys(evidence)}
        protected_sources={'original','baseline'}
        source_key=bound_source_key(r['track'],evidence)
        if source_key is not None: protected_sources.add(source_key)
        if images['candidate']['pixel_sha256'] in {images[k]['pixel_sha256'] for k in protected_sources}:
            return False,'candidate repeats the same visible pixels, not an improvement'
        if r['case_id']=='rain-night-selfie' and any(images[k]['size'][0]>=images[k]['size'][1] for k in ('original','baseline','candidate')):
            return False,'fixed regression requires portrait orientation'
    except (ImportError,OSError,ValueError,KeyError,TypeError,RuntimeError) as e:
        return False,'unavailable, non-image or invalid evidence: '+str(e)
    return True,'actual still images decoded and file bytes match record'

def decide(r, media_root=None):
    result=decide_record(r)
    result['media_files_verified']=False
    if not result['technical_candidate_pass'] and not (result['status']=='keep_baseline' and 'media_evidence' in r):
        return result
    ok,reason=verify_files(r,media_root)
    if not ok:
        result.update(status='hold',reason=reason,technical_candidate_pass=False,technical_independent_generation_pass=False,visual_pass=False,independent_generation_pass=False,update_baseline=False)
    else: result['media_files_verified']=True
    return result

class Tests(unittest.TestCase):
    def base(self):
        return dict(track='generate',baseline_available=True,candidate_visible=True,source_bound=False,edit_supported=False,user_feedback='accepted',target_improved=True,same_root_failures=0,comparisons={d:dict(state='improved' if d=='light' else 'same',evidence='fixture') for d in DIMS},gates={k:'pass' for k in GATES},case_id='rain-night-selfie',target_dimension='light',media_evidence={k:dict(id=k,sha256=FIXED_RAIN_SHA if ch=='a' else ch*64,observation='synthetic fixture') for k,ch in [('original','a'),('baseline','a'),('candidate','b')]},execution=dict(tool='fixture',kind='generated',source_mode='none',postprocessed=False,output_evidence='synthetic fixture'),gate_evidence={k:'synthetic fixture' for k in GATES},real_references=[dict(url='https://example.invalid/fixture',scope='test',observation='fixture',limitations='fixture',viewed=True)])
    def test_pass(self): self.assertTrue(decide_record(self.base())['independent_generation_pass'])
    def test_regression(self):
        r=self.base();r['comparisons']['overall']['state']='regressed'; self.assertEqual(decide_record(r)['status'],'reject')
    def test_reject(self):
        r=self.base();r['user_feedback']='rejected';r['same_root_failures']=2; self.assertTrue(decide_record(r)['change_path']);self.assertFalse(decide_record(r)['update_baseline'])
    def test_pending(self):
        r=self.base();r['user_feedback']='pending';self.assertEqual(decide_record(r)['status'],'candidate')
    def test_pending_technical(self):
        r=self.base();r['user_feedback']='pending';x=decide_record(r);self.assertTrue(x['technical_candidate_pass']);self.assertTrue(x['technical_independent_generation_pass']);self.assertFalse(x['visual_pass']);self.assertFalse(x['update_baseline'])
    def test_pending_failed_gate(self):
        r=self.base();r['user_feedback']='pending';r['gates']['G6']='unknown';self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_pixel(self):
        r=self.base();r['track']='pixel_adjustment';r['source_bound']=True;r['execution'].update(kind='pixel_adjustment',source_mode='strict_edit',source_id='baseline',binding_evidence='fixture');x=decide_record(r);self.assertTrue(x['visual_pass']);self.assertFalse(x['independent_generation_pass'])
    def test_reference(self):
        r=self.base();r['gates']['G6']='unknown';self.assertFalse(decide_record(r)['visual_pass'])
    def test_edit(self):
        r=self.base();r['track']='edit';self.assertEqual(decide_record(r)['status'],'blocked')
    def test_verified_edit(self):
        r=self.base();r.update(track='edit',source_bound=True,edit_supported=True);r['execution'].update(kind='generative_edit',source_mode='strict_edit',source_id='baseline',binding_evidence='fixture');x=decide_record(r);self.assertTrue(x['visual_pass']);self.assertFalse(x['independent_generation_pass'])
    def test_pixel_missing_source(self):
        r=self.base();r['track']='pixel_adjustment';r['execution']['kind']='pixel_adjustment';self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_unknown(self):
        r=self.base();r['comparisons']['subject']['state']='unknown';self.assertEqual(decide_record(r)['status'],'hold')
    def test_evidence(self):
        r=self.base();r['comparisons']['geometry']['evidence']='';self.assertEqual(decide_record(r)['status'],'hold')
    def test_missing_gate(self):
        r=self.base();del r['gates']['G5'];self.assertRaises(ValueError,decide_record,r)
    def test_no_improvement(self):
        r=self.base();r['target_improved']=False;self.assertEqual(decide_record(r)['status'],'keep_baseline')
    def test_absolute_fail(self):
        r=self.base();r['gates']['G2']='fail';x=decide_record(r);self.assertEqual(x['status'],'reject');self.assertFalse(x['update_baseline'])
    def test_unknown_never_promotes(self):
        r=self.base();r['gates']['G3']='unknown';self.assertFalse(decide_record(r)['update_baseline'])
    def test_relabel_baseline(self):
        r=self.base();r['media_evidence']['candidate']['sha256']=r['media_evidence']['baseline']['sha256'];self.assertEqual(decide_record(r)['status'],'hold')
    def test_missing_evidence(self):
        r=self.base();del r['gate_evidence'];self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_na_fixed(self):
        r=self.base();r['comparisons']['material']['state']='not_applicable';r['na_reasons']={'material':'fixture'};self.assertFalse(decide_record(r)['update_baseline'])
    def test_na_generic(self):
        r=self.base();r['case_id']='generic';r['comparisons']['material']['state']='not_applicable';r['na_reasons']={'material':'fixture'};self.assertTrue(decide_record(r)['technical_candidate_pass'])
    def test_reference_generation(self):
        r=self.base();r['track']='reference_generate';r['source_bound']=True;r['execution'].update(source_mode='reference',binding_evidence='fixture',source_id='baseline');x=decide_record(r);self.assertTrue(x['technical_candidate_pass']);self.assertFalse(x['technical_independent_generation_pass'])
    def test_relabel_reference(self):
        r=self.base();r['execution']['source_mode']='reference';self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_postprocessed_generation(self):
        r=self.base();r['execution']['postprocessed']=True;self.assertFalse(decide_record(r)['technical_independent_generation_pass'])
    def test_target_unrelated(self):
        r=self.base();r['target_dimension']='color';self.assertFalse(decide_record(r)['update_baseline'])
    def test_unseen_reference(self):
        r=self.base();r['real_references'][0]['viewed']=False;self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_invisible(self):
        r=self.base();r['candidate_visible']=False;self.assertEqual(decide_record(r)['status'],'hold')

    def test_original_anchor_tampering(self):
        r=self.base();r['media_evidence']['original']['sha256']='d'*64
        self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_original_same_id_different_hash(self):
        r=self.base();r['media_evidence']['baseline'].update(id='original',sha256='d'*64)
        self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_original_comparison_required(self):
        r=self.base();r['media_evidence']['baseline']['sha256']='d'*64
        self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_original_comparison_regression(self):
        r=self.base();r['media_evidence']['baseline']['sha256']='d'*64
        r['original_comparisons']={d:dict(state='same',evidence='fixture') for d in DIMS}
        r['original_comparisons']['overall']['state']='regressed'
        self.assertEqual(decide_record(r)['status'],'reject')
    def test_original_comparison_complete(self):
        r=self.base();r['media_evidence']['baseline']['sha256']='d'*64
        r['original_comparisons']={d:dict(state='same',evidence='fixture') for d in DIMS}
        self.assertTrue(decide_record(r)['technical_candidate_pass'])
    def test_original_comparison_unknown(self):
        r=self.base();r['media_evidence']['baseline']['sha256']='d'*64
        r['original_comparisons']={d:dict(state='same',evidence='fixture') for d in DIMS}
        r['original_comparisons']['material']['state']='unknown'
        self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_false_independent_source(self):
        r=self.base();r['execution']['source_id']='original'
        self.assertFalse(decide_record(r)['technical_independent_generation_pass'])
    def test_edit_postprocessed(self):
        r=self.base();r.update(track='edit',source_bound=True,edit_supported=True)
        r['execution'].update(kind='generative_edit',source_mode='strict_edit',source_id='baseline',binding_evidence='fixture',postprocessed=True)
        self.assertFalse(decide_record(r)['technical_candidate_pass'])

    def actual_fixture(self,root):
        r=self.base();r['case_id']='generic-test-fixture'
        from PIL import Image
        for k,color in [('original','red'),('baseline','red'),('candidate','blue')]:
            name=k+'.png';path=Path(root)/name
            Image.new('RGB',(12,16),color).save(path)
            r['media_evidence'][k].update(path=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        return r
    def test_actual_missing_directory(self):
        self.assertFalse(decide(self.base())['technical_candidate_pass'])
    def test_actual_file_hash(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.actual_fixture(d);self.assertTrue(decide(r,d)['media_files_verified'])
    def test_actual_file_changed(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.actual_fixture(d);(Path(d)/'candidate.png').write_bytes(b'changed')
            x=decide(r,d);self.assertFalse(x['technical_candidate_pass']);self.assertEqual(x['status'],'hold')
    def test_actual_file_missing(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.actual_fixture(d);(Path(d)/'candidate.png').unlink()
            self.assertFalse(decide(r,d)['technical_candidate_pass'])
    def test_actual_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.actual_fixture(d);r['media_evidence']['candidate']['path']='../not-authorized.bin'
            self.assertFalse(decide(r,d)['technical_candidate_pass'])

    def test_autonomous_missing_isolation(self):
        r=self.base();r['autonomous_test']=True;self.assertFalse(decide_record(r)['technical_candidate_pass'])
    def test_actual_non_image(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.actual_fixture(d);p=Path(d)/'candidate.png';p.write_bytes(b'not an image')
            r['media_evidence']['candidate']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertFalse(decide(r,d)['technical_candidate_pass'])
    def test_reencoded_same_pixels(self):
        from PIL import Image
        from PIL.PngImagePlugin import PngInfo
        with tempfile.TemporaryDirectory() as d:
            r=self.actual_fixture(d);p=Path(d)/'candidate.png';meta=PngInfo();meta.add_text('note','different encoding')
            Image.new('RGB',(12,16),'red').save(p,pnginfo=meta)
            r['media_evidence']['candidate']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertFalse(decide(r,d)['technical_candidate_pass'])

    def add_actual_evidence(self,r,root,key,color):
        from PIL import Image
        p=Path(root)/(key+'.png');Image.new('RGB',(12,16),color).save(p)
        r['media_evidence'][key]=dict(id=key,path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),observation='synthetic fixture')
    def source_fixture(self,root,track,source_key):
        r=self.actual_fixture(root)
        self.add_actual_evidence(r,root,source_key,'green')
        r.update(track=track,source_bound=True,edit_supported=track=='edit')
        r['execution'].update(kind={'reference_generate':'generated','edit':'generative_edit','pixel_adjustment':'pixel_adjustment'}[track],source_mode='reference' if track=='reference_generate' else 'strict_edit',source_id=source_key,binding_evidence='fixture')
        return r
    def test_input_source_separate_from_comparison_baseline(self):
        for track,key in [('reference_generate','reference_source'),('reference_generate','identity_anchor'),('edit','edit_source'),('pixel_adjustment','edit_source')]:
            with self.subTest(track=track,source=key), tempfile.TemporaryDirectory() as d:
                r=self.source_fixture(d,track,key)
                self.assertNotEqual(r['media_evidence'][key]['sha256'],r['media_evidence']['baseline']['sha256'])
                result=decide(r,d)
                self.assertTrue(result['technical_candidate_pass'])
                self.assertTrue(result['media_files_verified'])
                self.assertFalse(result['technical_independent_generation_pass'])
                r['execution']['source_id']='baseline'
                self.assertEqual(decide(r,d)['status'],'hold')
    def test_explicit_reference_precedes_identity_anchor(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.source_fixture(d,'reference_generate','reference_source')
            self.add_actual_evidence(r,d,'identity_anchor','yellow')
            self.assertTrue(decide(r,d)['technical_candidate_pass'])
            r['execution']['source_id']='identity_anchor'
            self.assertFalse(decide(r,d)['technical_candidate_pass'])
    def test_explicit_source_keeps_baseline_and_original_comparisons(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.source_fixture(d,'reference_generate','reference_source')
            r['comparisons']['overall']['state']='regressed'
            self.assertEqual(decide(r,d)['status'],'reject')
            r['comparisons']['overall']['state']='same'
            self.add_actual_evidence(r,d,'baseline','yellow')
            self.assertEqual(decide(r,d)['status'],'hold')
            r['original_comparisons']={k:dict(state='same',evidence='fixture') for k in DIMS}
            self.assertTrue(decide(r,d)['technical_candidate_pass'])
            r['original_comparisons']['overall']['state']='regressed'
            self.assertEqual(decide(r,d)['status'],'reject')
    def test_explicit_source_keeps_pending_user_state(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.source_fixture(d,'edit','edit_source');r['user_feedback']='pending'
            result=decide(r,d)
            self.assertTrue(result['technical_candidate_pass'])
            self.assertFalse(result['visual_pass'])
            self.assertFalse(result['update_baseline'])
    def test_declared_source_files_required(self):
        for key in SOURCE_FIELDS:
            with self.subTest(source=key), tempfile.TemporaryDirectory() as d:
                r=self.source_fixture(d,'reference_generate','reference_source')
                if key!='reference_source': self.add_actual_evidence(r,d,key,'yellow')
                self.assertTrue(decide(r,d)['technical_candidate_pass'])
                (Path(d)/r['media_evidence'][key]['path']).unlink()
                result=decide(r,d)
                self.assertFalse(result['technical_candidate_pass'])
                self.assertFalse(result['media_files_verified'])
                self.assertEqual(result['status'],'hold')
    def test_explicit_source_record_fields_required(self):
        for field in ('id','path','sha256','observation'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as d:
                r=self.source_fixture(d,'reference_generate','reference_source')
                del r['media_evidence']['reference_source'][field]
                self.assertFalse(decide(r,d)['technical_candidate_pass'])
    def test_explicit_source_bytes_and_decode_checked(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.source_fixture(d,'reference_generate','reference_source')
            p=Path(d)/r['media_evidence']['reference_source']['path'];p.write_bytes(b'not an image')
            self.assertFalse(decide(r,d)['technical_candidate_pass'])
            r['media_evidence']['reference_source']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertFalse(decide(r,d)['technical_candidate_pass'])
    def test_explicit_input_pixels_cannot_be_reused_as_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.source_fixture(d,'reference_generate','reference_source')
            self.add_actual_evidence(r,d,'candidate','green')
            self.assertFalse(decide(r,d)['technical_candidate_pass'])

if __name__=='__main__':
    if sys.argv[1:]==['--self-test']: unittest.main(argv=[sys.argv[0]])
    else:
        import argparse
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument('record', type=Path, help='review JSON; media paths are relative to this file')
        path=parser.parse_args().record
        try:
            record=json.loads(path.read_text(encoding='utf-8-sig'))
            result=decide(record,path.resolve().parent)
        except (OSError,ValueError) as exc:
            parser.error(str(exc))
        print(json.dumps(result,ensure_ascii=False,indent=2))
