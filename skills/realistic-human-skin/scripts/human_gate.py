"""Validate still-image review records for H01-H08/H10; never score pixels for realism."""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import hashlib,json,re,tempfile,unittest
from pathlib import Path
from media_check import inspect_image

CASES={f'H{i:02d}' for i in range(1,9)}|{'H10'}
GATES={f'H{i}' for i in range(9)}
COMMON_DIMS={'identity','anatomy','expression','environment','lighting','capture_style','overall'}
DIMS=COMMON_DIMS | {'S1','S2','S3','S4'}  # complete historical records
CURRENT_DIMS=COMMON_DIMS | {'physical_state','regional_texture','restrained_imperfections','highlight_distribution'}
SAME_ROLE={'H02','H03','H04','H05','H06','H08','H10'}

def text(v): return isinstance(v,str) and bool(v.strip())
def evidence(v): return isinstance(v,dict) and text(v.get('observation')) and text(v.get('id')) and text(v.get('path')) and isinstance(v.get('sha256'),str) and bool(re.fullmatch('[a-f0-9]{64}',v['sha256']))

def review(r,root):
    def out(state,why,passed=False):
        return {'status':state,'reason':why,'technical_still_pass':passed,'user_accepted':passed and r.get('user_feedback')=='accepted','update_baseline':passed and r.get('user_feedback')=='accepted','video_pass':False}
    if not isinstance(r,dict): return out('hold','expected a still review JSON object')
    if r.get('user_feedback')=='rejected': return out('reject','user rejection')
    case=r.get('case_id')
    if not text(case) or case not in CASES or r.get('user_feedback') not in ('pending','accepted'): return out('hold','invalid still case or user feedback')
    g=r.get('gates',{})
    if not isinstance(g,dict) or set(g)!=GATES: return out('hold','incomplete H0-H8 record')
    if any(isinstance(v,dict) and v.get('state')=='fail' for v in g.values()): return out('reject','absolute gate failed')
    unknown_gates=[]
    for k,v in sorted(g.items()):
        if k!='H6' and isinstance(v,dict) and v.get('state')=='unknown':
            unknown_gates.append(k)
        elif not isinstance(v,dict) or not text(v.get('evidence')) or v.get('state')!=('not_applicable' if k=='H6' else 'pass'):
            return out('hold','missing or invalid still gate: '+k)
    imgs=r.get('media_evidence',{})
    if not isinstance(imgs,dict) or not all(evidence(imgs.get(k)) for k in ('original','baseline','candidate','identity_anchor')): return out('hold','missing image evidence')
    source_keys=tuple(k for k in ('reference_source','edit_source') if k in imgs)
    if not all(evidence(imgs[k]) for k in source_keys): return out('hold','invalid source image evidence')
    if 'edit_source' in imgs and imgs['edit_source'].get('identity_anchor_id')!=imgs['identity_anchor']['id']: return out('hold','edit source not linked to identity anchor')
    if imgs['original']['id']==imgs['baseline']['id'] and imgs['original']['sha256']!=imgs['baseline']['sha256']: return out('hold','original identity conflict')
    # Do not let JSON key order, or uncertainty against B, hide a known loss against O.
    keys=['comparisons']
    if 'original_comparisons' in r:
        keys.append('original_comparisons')
    regressions=[]; unknown=[]; missing=[]
    for key in keys:
        c=r.get(key)
        if not isinstance(c,dict) or set(c) not in (DIMS,CURRENT_DIMS):
            return out('hold','incomplete or ambiguous '+key)
        for d,v in sorted(c.items()):
            if not isinstance(v,dict) or not text(v.get('evidence')):
                missing.append(key+'.'+d)
            elif v.get('state')=='regressed':
                regressions.append(key+': '+d)
            elif v.get('state') not in ('same','improved'):
                unknown.append(key+'.'+d)
    if regressions:
        result=out('reject','; '.join(regressions))
        if unknown: result['unknown_comparisons']=unknown
        if unknown_gates: result['unknown_gates']=unknown_gates
        return result
    if imgs['original']['sha256']!=imgs['baseline']['sha256'] and 'original_comparisons' not in r:
        return out('hold','incomplete original_comparisons')
    if unknown_gates: return out('hold','unknown still gate: '+', '.join(unknown_gates))
    if missing: return out('hold','missing observation: '+', '.join(missing))
    if unknown: return out('hold','unknown comparison: '+', '.join(unknown))
    refs=r.get('real_references',[])
    if case!='H06' and (not isinstance(refs,list) or not refs or any(not isinstance(v,dict) or v.get('viewed') is not True or not all(text(v.get(k)) for k in ('url','scope','observation','limitations')) or not v['url'].startswith(('http://','https://')) for v in refs)):
        return out('hold','missing viewed photo calibration')
    if case=='H06' and not text(r.get('style_preservation_evidence')): return out('hold','missing style preservation evidence')
    ex=r.get('execution',{})
    if not isinstance(ex,dict) or not all(text(ex.get(k)) for k in ('tool','output_evidence')) or ex.get('postprocessed') is not False: return out('hold','unverified generation path')
    track=ex.get('track')
    if track not in ('text_generate','reference_generate','strict_edit'): return out('hold','invalid still track')
    if case in SAME_ROLE and track=='text_generate': return out('hold','same-role case needs verified source condition')
    if case=='H08' and track!='strict_edit': return out('hold','H08 requires verified edit')
    if track=='text_generate':
        if ex.get('source_id') is not None or ex.get('binding_evidence') is not None: return out('hold','independent track has a source')
    else:
        expected=imgs.get('edit_source',imgs['baseline'])['id'] if track=='strict_edit' else imgs['identity_anchor']['id']
        if ex.get('source_id')!=expected or not text(ex.get('binding_evidence')) or ex.get('capability') not in (('A',) if track=='strict_edit' else ('A','B')):
            return out('hold','source binding not established')
        if track=='strict_edit' and not text(ex.get('edit_scope_evidence')): return out('hold','missing edit scope evidence')
    if case in SAME_ROLE and not text(r.get('identity_continuity_evidence')): return out('hold','no identity continuity evidence')
    if case=='H10' and not text(r.get('composition_evidence')): return out('hold','no observed combined result')
    if r.get('autonomous_test') is True:
        iso=ex.get('test_isolation',{})
        if not isinstance(iso,dict) or not all(iso.get(k) is True for k in ('explicit_inputs_only','private_review','zero_extra_cost_verified')) or not text(iso.get('evidence')): return out('hold','isolation not established')
        allowed,actual=iso.get('allowed_source_ids'),iso.get('submitted_source_ids')
        if not isinstance(allowed,list) or not isinstance(actual,list) or not all(text(x) for x in allowed+actual) or len(set(actual))!=len(actual) or any(x not in allowed for x in actual): return out('hold','invalid source allowlist')
        if actual!=([] if track=='text_generate' else [ex['source_id']]): return out('hold','unexpected actual source inputs')
    try:
        decoded={k:inspect_image(root,imgs[k]) for k in ('original','baseline','candidate','identity_anchor')+source_keys}
    except (ImportError,OSError,ValueError,KeyError,TypeError,RuntimeError) as e: return out('hold','invalid image evidence: '+str(e))
    protected_sources={'original','baseline','identity_anchor'}
    if track=='strict_edit' and 'edit_source' in imgs: protected_sources.add('edit_source')
    if decoded['candidate']['pixel_sha256'] in {decoded[k]['pixel_sha256'] for k in protected_sources}: return out('hold','reused image is not a new still')
    # H08 is a local skin repair. Evaluate C against B, not the last table
    # visited (possibly O). Neither better lighting nor a better pose suffices.
    baseline = r['comparisons']
    if case == 'H08':
        skin = baseline.keys() - COMMON_DIMS  # one complete current or historical quartet
        if 'target_dimension' in r:
            target = r['target_dimension']
            if not text(target) or target not in skin:
                return out('hold', 'H08 target_dimension must name a skin dimension in comparisons')
            skin = {target}
        if not any(baseline[k]['state'] == 'improved' for k in skin):
            return out('keep_baseline', 'H08: no evidenced skin target improvement over baseline')
    elif not any(v['state']=='improved' for v in baseline.values()): return out('keep_baseline','no evidenced improvement')
    return out('candidate' if r['user_feedback']=='pending' else 'promote','record and decoded files checked; visual judgment remains reviewer-supplied',True)

class Tests(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);imgs={}
        for k,color in [('original','red'),('baseline','red'),('candidate','blue'),('identity_anchor','red')]:
            p=self.root/(k+'.png');Image.new('RGB',(12,16),color).save(p);imgs[k]=dict(id=k,path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),observation='fixture only')
        self.r=dict(case_id='H04',user_feedback='pending',media_evidence=imgs,gates={k:dict(state='not_applicable' if k=='H6' else 'pass',evidence='fixture') for k in GATES},comparisons={k:dict(state='improved' if k=='lighting' else 'same',evidence='fixture') for k in DIMS},identity_continuity_evidence='fixture',real_references=[dict(url='https://example.invalid/fixture',scope='fixture',observation='fixture',limitations='fixture',viewed=True)],execution=dict(track='reference_generate',tool='fixture',output_evidence='fixture',postprocessed=False,source_id='identity_anchor',binding_evidence='fixture',capability='B'))
    def tearDown(self): self.temp.cleanup()
    def check(self,expected): self.assertEqual(review(self.r,self.root)['status'],expected)
    def test_candidate(self): self.check('candidate');self.assertFalse(review(self.r,self.root)['video_pass'])
    def test_regression(self): self.r['comparisons']['S2']['state']='regressed';self.check('reject')
    def test_no_video_claim(self): self.r['gates']['H6']['state']='pass';self.check('hold')
    def test_edit_only(self): self.r['case_id']='H08';self.check('hold')
    def test_identity(self): self.r['execution']['source_id']='other';self.check('hold')
    def test_text_same_role(self): self.r['execution']['track']='text_generate';self.check('hold')
    def test_rejected(self): self.r['user_feedback']='rejected';self.check('reject')
    def test_missing_reference(self): self.r['real_references']=[];self.check('hold')
    def test_combined(self): self.r['case_id']='H10';self.check('hold')
    def test_file_changed(self): (self.root/'candidate.png').write_bytes(b'fake');self.check('hold')
    def test_missing_isolation(self): self.r['autonomous_test']=True;self.check('hold')
    def test_no_improvement(self): self.r['comparisons']['lighting']['state']='same';self.check('keep_baseline')
    def test_original_comparison(self):
        from PIL import Image
        p=self.root/'baseline.png';Image.new('RGB',(12,16),'green').save(p);self.r['media_evidence']['baseline']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();self.check('hold')

    def add_image(self,key,color,**extra):
        from PIL import Image
        p=self.root/(key+'.png');Image.new('RGB',(12,16),color).save(p)
        self.r['media_evidence'][key]=dict(id=key,path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),observation='fixture only',**extra)
    def edit_fixture(self):
        self.add_image('edit_source','green',identity_anchor_id=self.r['media_evidence']['identity_anchor']['id'])
        self.r['case_id']='H08'
        self.r['comparisons']['S2']['state']='improved'
        self.r['execution'].update(track='strict_edit',source_id='edit_source',capability='A',edit_scope_evidence='fixture')
    def test_reference_anchor_separate_from_baseline(self):
        self.add_image('identity_anchor','green')
        self.assertNotEqual(self.r['media_evidence']['identity_anchor']['sha256'],self.r['media_evidence']['baseline']['sha256'])
        self.check('candidate')
        self.r['execution']['source_id']='baseline';self.check('hold')
    def test_reference_source_cannot_replace_human_identity_anchor(self):
        self.add_image('reference_source','yellow');self.check('candidate')
        self.r['execution']['source_id']='reference_source';self.check('hold')
    def test_edit_source_separate_from_baseline(self):
        self.edit_fixture()
        self.assertNotEqual(self.r['media_evidence']['edit_source']['sha256'],self.r['media_evidence']['baseline']['sha256'])
        result=review(self.r,self.root)
        self.assertTrue(result['technical_still_pass'])
        self.assertFalse(result['user_accepted'])
        self.assertFalse(result['update_baseline'])
        self.r['execution']['source_id']='baseline';self.check('hold')
    def test_legacy_edit_source_falls_back_to_baseline(self):
        self.r['case_id']='H08'
        self.r['execution'].update(track='strict_edit',source_id='baseline',capability='A',edit_scope_evidence='fixture')
        self.check('keep_baseline')  # lighting alone does not repair skin
        self.r['comparisons']['S2']['state']='improved'
        self.check('candidate')
    def test_explicit_edit_requires_matching_identity_link(self):
        self.edit_fixture()
        self.r['media_evidence']['edit_source']['identity_anchor_id']='another-person';self.check('hold')
        del self.r['media_evidence']['edit_source']['identity_anchor_id'];self.check('hold')
    def test_explicit_edit_keeps_baseline_and_original_comparisons(self):
        self.edit_fixture()
        self.r['comparisons']['overall']['state']='regressed';self.check('reject')
        self.r['comparisons']['overall']['state']='same'
        self.add_image('baseline','yellow');self.check('hold')
        self.r['original_comparisons']={k:dict(state='same',evidence='fixture') for k in DIMS}
        self.check('candidate')
        self.r['original_comparisons']['overall']['state']='regressed';self.check('reject')
    def test_explicit_edit_file_required(self):
        self.edit_fixture();(self.root/'edit_source.png').unlink();self.check('hold')
    def test_declared_reference_source_file_required(self):
        self.add_image('reference_source','yellow');(self.root/'reference_source.png').unlink();self.check('hold')
    def test_explicit_source_fields_required(self):
        self.edit_fixture()
        for field in ('id','path','sha256','observation'):
            with self.subTest(field=field):
                value=self.r['media_evidence']['edit_source'].pop(field)
                self.check('hold')
                self.r['media_evidence']['edit_source'][field]=value
    def test_explicit_edit_bytes_and_decode_checked(self):
        self.edit_fixture();p=self.root/'edit_source.png';p.write_bytes(b'not an image');self.check('hold')
        self.r['media_evidence']['edit_source']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();self.check('hold')
    def test_explicit_edit_pixels_cannot_be_reused_as_candidate(self):
        self.edit_fixture();self.add_image('candidate','green');self.check('hold')

if __name__=='__main__':
    import argparse
    if sys.argv[1:]==['--self-test']:
        unittest.main(argv=[sys.argv[0]])
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument('record',type=Path,help='UTF-8 still review JSON (optional BOM)')
        args=parser.parse_args()
        try:
            path=args.record.resolve()
            record=json.loads(path.read_text(encoding='utf-8-sig'))
        except (OSError,ValueError,RuntimeError) as exc:
            parser.error(f'cannot read record {args.record}: {exc}')
        print(json.dumps(review(record,path.parent),ensure_ascii=False,indent=2))
