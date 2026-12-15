"""Synchronize standalone skill copies from shared source. Run from any directory."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
def sync(check=False):
    pairs=[]
    for mod in ('lighting-design','gpt-image-26-sunburst'):
        pairs.append((ROOT/'shared/handoff_contract.py',ROOT/'skills'/mod/'scripts/handoff_contract.py'))
        for p in (ROOT/'shared/handoff-v2').rglob('*'):
            if p.is_file():pairs.append((p,ROOT/'skills'/mod/'assets/handoff-v2'/p.relative_to(ROOT/'shared/handoff-v2')))
    for name in ('compose_contract.py','media_check.py','release_suite.py','select_probe.py'):
        for mod in ('realistic-human-skin','realistic-photography'):
            pairs.append((ROOT/'shared'/name,ROOT/'skills'/mod/'scripts'/name))
    for name in ('integration.md','release-suite.md','scene-transfer.md','tool-adapter.md'):
        for mod in ('realistic-human-skin','realistic-photography'):
            pairs.append((ROOT/'shared'/name,ROOT/'skills'/mod/'references'/name))
    for a,b in pairs:
        if check:
            if not b.is_file() or a.read_bytes()!=b.read_bytes():raise ValueError('shared drift: '+str(b))
        else:b.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(a,b)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args();sync(a.check)
