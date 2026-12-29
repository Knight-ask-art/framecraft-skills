"""Version-level still release audit, independent of individual candidate gates.
Run: python release_suite.py manifest.json PHOTO_ROOT HUMAN_ROOT
Each manifest slot maps to a JSON review record in its own evidence directory.
Never generates images, infers realism, or upgrades the immutable baseline.
"""
import sys
import hashlib, importlib.util, json
from contextlib import contextmanager
from pathlib import Path

PHOTO = {
    'rain_text': ('rain-night-selfie', 'generate'),
    'rain_reference': ('rain-night-selfie', 'reference_generate'),
    'rain_edit': ('rain-night-selfie', 'edit'),
    'daylight': ('R49', 'generate'),
    'edit_protection': ('R03', 'edit'),
    'product': ('R16', 'edit'),
    'combined': ('R25', 'reference_generate'),
}
HUMAN = {f'H{i:02d}':f'H{i:02d}' for i in range(1,9)} | {'H10':'H10','H07_second':'H07'}
SAME_ROLE={'H01','H02','H03','H04','H05','H06','H08','H10'}
RAIN_CHECKS={'R37','R38','R41','R43'}

def source_digest(p):
    data=p.read_bytes()
    if p.suffix.lower() in {'.py','.md','.json','.jsonl','.yaml','.yml','.txt','.svg','.html','.ps1'}:
        data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()

def tree_hash(root):
    """Bind records to one exact set of skill source files (not ZIP timestamps)."""
    h=hashlib.sha256()
    for p in sorted(root.rglob('*')):
        if p.is_symlink(): raise ValueError('unexpected symlink: '+str(p))
        if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':
            h.update(p.relative_to(root).as_posix().encode()+b'\0'+bytes.fromhex(source_digest(p)))
    return h.hexdigest()

def local(root,name):
    if not isinstance(name,str): raise ValueError('record path missing')
    p=Path(name)
    if p.is_absolute() or '..' in p.parts: raise ValueError('record path escapes evidence root')
    q=(root/p).resolve(strict=True)
    if root not in q.parents or not q.is_file(): raise ValueError('invalid record file')
    return q

@contextmanager
def load_gate(root, filename):
    """Keep one gate's local imports isolated through its last call."""
    path=root/'scripts'/filename
    directory=path.parent
    # Installed gates share a flat script namespace (e.g. media_check).
    # Also account for regular local packages and their cached children.
    names={p.stem for p in directory.glob('*.py')}
    names.update(p.name for p in directory.iterdir() if (p/'__init__.py').is_file())
    names.add(path.stem)

    def local_name(name):
        return name.split('.',1)[0] in names

    saved={name:module for name,module in sys.modules.copy().items() if local_name(name)}
    saved_path=sys.path[:]
    try:
        for name in saved:
            del sys.modules[name]
        sys.path.insert(0,str(directory))
        spec=importlib.util.spec_from_file_location(path.stem,path)
        if spec is None or spec.loader is None:
            raise ImportError('cannot load gate: '+str(path))
        module=importlib.util.module_from_spec(spec)
        sys.modules[path.stem]=module
        spec.loader.exec_module(module)
        yield module
    finally:
        for name in list(sys.modules):
            if local_name(name):
                del sys.modules[name]
        sys.modules.update(saved)
        sys.path[:]=saved_path

def audit(manifest,root,photo_root,human_root):
    root=Path(root).resolve();photo_root=Path(photo_root).resolve();human_root=Path(human_root).resolve()
    errors=[]; passed={}; records={}; pixels={}; anchor_pixels={}
    if not isinstance(manifest,dict): return {'ready':False,'errors':['invalid manifest'],'video_verified':False}
    hashes={group:tree_hash(skillroot) for group,skillroot in [('photo',photo_root),('human',human_root)]}
    for group,slots,skillroot in [('photo',PHOTO,photo_root),('human',HUMAN,human_root)]:
        expected=hashes[group]
        if not isinstance(manifest.get('skill_hashes'),dict) or manifest['skill_hashes'].get(group)!=expected: errors.append(group+': package source hash missing or changed')
        section=manifest.get(group,{})
        filename='regression_gate.py' if group=='photo' else 'human_gate.py'
        with load_gate(skillroot,filename) as gate:
            if not isinstance(section,dict): errors.append(group+': malformed section');continue
            for slot,contract in slots.items():
                key=group+'/'+slot
                try:
                    recpath=local(root,section.get(slot));r=json.loads(recpath.read_text(encoding='utf-8'))
                    if r.get('skill_tree_sha256')!=expected: raise ValueError('record belongs to another skill source revision')
                    if r.get('autonomous_test') is not True: raise ValueError('autonomous source isolation required')
                    if group=='photo':
                        if (r.get('case_id'),r.get('track'))!=contract: raise ValueError('wrong case or track')
                        if slot=='rain_text':
                            checks=r.get('rain_subchecks',{})
                            if set(checks)!=RAIN_CHECKS or not all(isinstance(v,dict) and v.get('state')=='pass' and isinstance(v.get('evidence'),str) and v['evidence'].strip() for v in checks.values()): raise ValueError('fixed rain subcheck evidence missing')
                        result=gate.decide(r,recpath.parent)
                        if not result.get('technical_candidate_pass') or not result.get('media_files_verified'): raise ValueError(result.get('reason','photo failed'))
                    else:
                        if r.get('case_id')!=contract: raise ValueError('wrong human case')
                        if slot=='H04' and r.get('execution',{}).get('track')!='reference_generate': raise ValueError('H04 must review the rain reference generation, not a different execution track')
                        result=gate.review(r,recpath.parent)
                        if not result.get('technical_still_pass'): raise ValueError(result.get('reason','human failed'))
                    img=r['media_evidence']['candidate'];pixel=gate.inspect_image(recpath.parent,img)['pixel_sha256']
                    if pixel in pixels.values():
                        peers=[k for k,v in pixels.items() if v==pixel]
                        # H04 and its matching rain reference are the only intentional shared candidate.
                        if set(peers+[key])!={'photo/rain_reference','human/H04'}: raise ValueError('candidate reused across distinct cases: '+','.join(peers))
                    if group=='human':
                        anchor_pixels[key]=gate.inspect_image(recpath.parent,r['media_evidence']['identity_anchor'])['pixel_sha256']
                    pixels[key]=pixel;records[key]=r;passed[key]=result['status']
                except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError,RuntimeError) as e:
                    errors.append(key+': '+str(e))
    if all('human/'+k in records for k in SAME_ROLE):
        anchors={records['human/'+k]['media_evidence']['identity_anchor']['sha256'] for k in SAME_ROLE}
        if len(anchors)!=1: errors.append('human: cross-scene identity anchor mismatch')
        if 'human/H07' in records and 'human/H07_second' in records:
            anchors |= {records['human/'+k]['media_evidence']['identity_anchor']['sha256'] for k in ('H07','H07_second')}
            if len(anchors)!=3: errors.append('human: diversity cases require two separate original characters')
            roles={anchor_pixels['human/'+k] for k in ('H01','H07','H07_second')}
            if len(roles)!=3: errors.append('human: diversity anchors repeat identical decoded pixels; metadata changes do not create a role')
    if 'photo/rain_reference' in records and 'human/H04' in records:
        if pixels['photo/rain_reference']!=pixels['human/H04']: errors.append('H04 must review the identical rain reference candidate under both skills')
    required=len(PHOTO)+len(HUMAN)
    return {'ready':not errors and len(passed)==required,'passed':passed,'required':required,'errors':errors,'video_verified':False,'formal_user_acceptance':False,'note':'Record/file audit only; relies on genuine reviewer observations; no automatic baseline promotion.'}

if __name__=='__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path, help='review manifest JSON')
    parser.add_argument('photo_root', type=Path, help='complete realistic-photography directory')
    parser.add_argument('human_root', type=Path, help='complete realistic-human-skin directory')
    args = parser.parse_args()

    try:
        path = args.manifest.resolve()
        manifest = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        parser.error(f'cannot read manifest {args.manifest}: {exc}')
    try:
        result = audit(manifest, path.parent, args.photo_root, args.human_root)
    except (OSError, ImportError, ValueError) as exc:
        parser.error(f'cannot load both skill packages: {exc}')
    print(json.dumps(result, ensure_ascii=False, indent=2))
