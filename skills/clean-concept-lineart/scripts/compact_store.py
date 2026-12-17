#!/usr/bin/env python3
"""V2.6 compact index, review proxies and explicitly restored immutable evidence.
Never draws, calls models, downloads data or treats a preview as an original.
"""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse, hashlib, json, struct, zipfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
MANIFEST='references/v26/store.json'

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def canonical(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def has_store(root=ROOT):return (Path(root)/MANIFEST).is_file()
def store(root=ROOT):
    m=read(Path(root)/MANIFEST)
    if m.get('schema')!=1:raise ValueError('unsupported compact store')
    return m
def safe(root,relative):
    root=Path(root).resolve();p=(root/relative).resolve()
    if not p.is_relative_to(root) or p==root:raise ValueError('unsafe asset path')
    return p
def image_hashes(p):
    with Image.open(p) as img:
        im=img.convert('RGB');w,h=im.size;data=struct.pack('>II',w,h)+im.tobytes()
    return [w,h],hashlib.sha256(data).hexdigest(),hashlib.sha256(b'RGB8\0'+data).hexdigest()
def all_restored(root=ROOT):
    m=store(root);return all(safe(root,p).is_file() for p in m['archive_assets'])
def checked_original(root,rec):
    p=safe(root,rec['path'])
    if not p.is_file():return None
    dims,pixel,_=image_hashes(p)
    if digest(p)!=rec['sha256'] or dims!=rec['size'] or pixel!=rec['pixel_sha256']:raise ValueError('restored original identity changed: '+rec['id'])
    return p

def validate_index(root,cat):
    """Validate the audited metadata baseline and present files, not absent original pixels."""
    m=store(root)
    if canonical(cat) not in m['catalog_sha256']:raise ValueError('compact catalog changed; use audited full intake before updating')
    rows={};previews=m['previews']
    for a in cat['assets']:
        r=dict(a);rid=a['id'];archive_rec=m['archive_assets'].get(a['path'])
        if not archive_rec or archive_rec['sha256']!=a['sha256']:raise ValueError('catalog/archive identity mismatch: '+rid)
        original=checked_original(root,a)
        r['original_availability']='verified-local' if original else 'archive-only'
        if rid in previews:
            p=previews[rid];f=safe(root,p['path'])
            if not f.is_file():
                r['preview_availability']='preview-absent';rows[rid]=r;continue
            dims,pixel,_=image_hashes(f)
            if p['original_sha256']!=a['sha256'] or digest(f)!=p['sha256'] or dims!=p['size'] or pixel!=p['pixel_sha256']:raise ValueError('review preview identity changed: '+rid)
            r['review_preview']=dict(p)
        rows[rid]=r
    return rows

def check_image(p,root=ROOT):
    """Block known exact rejected and review-only preview identities across modes.
    Hashes do not detect visually similar redraws; visual inspection still required.
    """
    if p is None or not has_store(root):return
    m=store(root);cat=read(Path(root)/'references/v24/catalog.json');extra=read(Path(root)/'references/v25/extra-failures.json')
    h=digest(p);_,px,lp=image_hashes(p)
    badsha=set(cat['denied_sha256'])|set(m['historical_rejected_file_sha256'])|{a['sha256'] for a in extra['assets']}
    badpx=set(cat['denied_pixel_sha256'])|{a['pixel_sha256'] for a in extra['assets']}
    if h in badsha or px in badpx or lp in m['historical_rejected_local_pixel_sha256']:raise ValueError('rejected image identity cannot be source/base/reference/candidate')
    if any(h==r['sha256'] or px==r['pixel_sha256'] for r in m['previews'].values()):raise ValueError('review-only preview cannot be source/base/reference/candidate; restore original')

def check_case(workspace,case,root=ROOT):
    if not has_store(root):return
    if case in store(root)['archived_cases'] and not (Path(workspace)/case/'state.json').is_file():raise ValueError('archived case must be restored; do not initialize over history')

def restore(archive,root=ROOT,*,ids=(),case=None,workspace=None,all_assets=False):
    root=Path(root);m=store(root);archive=Path(archive)
    if digest(archive)!=m['archive_sha256']:raise ValueError('research archive identity mismatch')
    if sum(bool(x) for x in (ids,case,all_assets))!=1:raise ValueError('select asset IDs, one case or all assets')
    if case:
        if case not in m['archived_cases'] or not workspace:raise ValueError('known archived case and workspace required')
        selected=m['archived_cases'][case];dest_root=Path(workspace);prefix=f'assets/rc2/case-workspace/{case}/'
        destination=lambda path:safe(dest_root,case+'/'+path.removeprefix(prefix))
    else:
        dest_root=root;destination=lambda path:safe(root,path)
        if all_assets:selected=list(m['archive_assets'])
        else:
            cat=read(root/'references/v24/catalog.json');extra=read(root/'references/v25/extra-failures.json');byid={a['id']:a for a in cat['assets']+extra['assets']}
            # Never copy an individual failure into the live reference area; full diagnostic archive is separate.
            selected=[]
            for i in ids:
                if i not in byid:raise ValueError('unknown asset ID: '+i)
                a=byid[i]
                if a['kind']=='failure':raise ValueError('failures are diagnosis only; inspect in separate archive')
                if a['kind']=='incumbent':raise ValueError('restore complete historical case, not just incumbent')
                selected.append(a['path'])
    selected=list(dict.fromkeys(selected));written=[];pending=[]
    with zipfile.ZipFile(archive) as z:
        # Validate the whole selected set before writing any file.
        for path in selected:
            rec=m['archive_assets'][path];dest=destination(path);data=z.read(m['archive_prefix']+path)
            if hashlib.sha256(data).hexdigest()!=rec['sha256'] or len(data)!=rec['bytes']:raise ValueError('archived file identity mismatch: '+path)
            if dest.exists() and (not dest.is_file() or digest(dest)!=rec['sha256']):raise ValueError('will not overwrite changed file or state: '+str(dest))
            pending.append((dest,data,rec))
        for dest,data,rec in pending:
            if not dest.exists():
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f:f.write(data)
            if digest(dest)!=rec['sha256']:raise ValueError('restored file verification failed')
            written.append(str(dest))
    return {'status':'restored-exact-originals','files':written,'count':len(written),'archive_sha256':m['archive_sha256'],'visual_acceptance':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);sp=p.add_subparsers(dest='cmd',required=True);sp.add_parser('status');q=sp.add_parser('restore', help='requires the exact separately held research archive; not included in the public package');q.add_argument('--archive',type=Path,required=True);q.add_argument('--asset',action='append',default=[]);q.add_argument('--case');q.add_argument('--workspace',type=Path);q.add_argument('--all',action='store_true',help='research sandbox only; restores full bulky assets')
    a=p.parse_args()
    try:
        m=store(a.root)
        if a.cmd=='restore':out=restore(a.archive,a.root,ids=a.asset,case=a.case,workspace=a.workspace,all_assets=a.all)
        else:out={'status':'compact-index','archived_files':len(m['archive_assets']),'local_review_previews':sum(safe(a.root,x['path']).is_file() for x in m['previews'].values()),'preview_bytes':sum(safe(a.root,x['path']).stat().st_size for x in m['previews'].values() if safe(a.root,x['path']).is_file()),'original_files_present':sum(safe(a.root,p).is_file() for p in m['archive_assets']),'archive_sha256':m['archive_sha256'],'archived_cases':list(m['archived_cases']),'visual_acceptance':False}
        print(json.dumps(out,ensure_ascii=False,indent=2));return 0
    except (ValueError,KeyError,OSError,zipfile.BadZipFile) as e:print(json.dumps({'status':'blocked','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
