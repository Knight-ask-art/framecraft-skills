"""Release regressions exercised against the installed runtime."""
import importlib.util,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(file,name):
    spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Runtime(unittest.TestCase):
    def command(self,mod,*args,code=0):
        p=subprocess.run([sys.executable,'-B',str(ROOT/'skills'/mod/'scripts'/args[0]),*args[1:]],capture_output=True,text=True,encoding='utf8')
        self.assertEqual(p.returncode,code,p.stdout+p.stderr);return p.stdout
    def test_lineart_missing_previews(self):
        for args in [('validate',),('retrieve','--mode','scene','--setting','architecture','--case','new','--family','new','--tags','stairs','placement')]:
            json.loads(self.command('clean-concept-lineart','layout_kb.py',*args))
        data=json.loads(self.command('clean-concept-lineart','compact_store.py','status'))
        self.assertEqual(data['local_review_previews'],0);self.assertEqual(data['preview_bytes'],0)
    def test_optional_extensions_both_ends(self):
        for name in ('lighting-design','gpt-image-26-sunburst'):
            file=ROOT/'skills'/name/'scripts/handoff_contract.py'
            m=load(file,name)
            h=json.loads((file.parent.parent/'assets/handoff-v2/examples/handoff.json').read_text(encoding='utf-8'))
            h.pop('extensions',None)
            h=m.seal(h,'handoff_id')
            m.validate_handoff(h)
            h['protocol']='invalid'
            with self.assertRaises((ValueError,KeyError)):m.validate_handoff(h)
    def test_light_catalog(self):
        data=json.loads(self.command('lighting-design','knowledge_base.py','validate-catalog'))
        self.assertEqual(data['status'],'catalog_valid')
    def test_local_links(self):
        import re
        for f in ROOT.rglob('*.md'):
            if '.git' in f.parts:continue
            for link in re.findall(r'\]\(([^)\n]+)\)',f.read_text(encoding='utf8')):
                link=link.split('#')[0]
                if link and not re.match('https?:|mailto:',link):
                    self.assertTrue((f.parent/link).exists(),str(f)+': '+link)
    def test_cli_usage(self):
        for mod,files in [('realistic-human-skin',['compose_contract.py','human_gate.py','release_suite.py']),('realistic-photography',['compose_contract.py','regression_gate.py','release_suite.py'])]:
            for f in files:
                self.command(mod,f,'--help');self.command(mod,f,code=2)
    def test_shared_sync(self):
        load(ROOT/'tools/sync_shared.py','sync').sync(True)
    def test_shared_sync_orphan_copy(self):
        m=load(ROOT/'tools/sync_shared.py','sync_orphan')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            shutil.copytree(ROOT/'shared',root/'shared',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
            m.ROOT=root
            for source,copy in m.mirror_pairs(m.handoff_assets()):
                target=root/copy
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(root/source,target)
            orphan=root/'skills/lighting-design/assets/handoff-v2/orphan.json'
            orphan.write_text('{}\n',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'orphan'):
                m.sync(True)
    def test_source_hash_lf(self):
        m=load(ROOT/'shared/release_suite.py','release_hash')
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'x.md';p.write_bytes(b'a\nb\n');a=m.tree_hash(Path(temp));p.write_bytes(b'a\r\nb\r\n')
            self.assertEqual(a,m.tree_hash(Path(temp)));p.write_bytes(b'changed\n');self.assertNotEqual(a,m.tree_hash(Path(temp)))
    def test_metadata(self):
        import yaml
        for mod in (ROOT/'skills').iterdir():
            if not mod.is_dir():continue
            with self.subTest(skill=mod.name):
                metadata = yaml.safe_load((mod/'agents/openai.yaml').read_text(encoding='utf-8'))
                self.assertIn('$'+mod.name, metadata['interface']['default_prompt'])
                policy = metadata.get('policy')
                self.assertIsInstance(policy, dict)
                self.assertEqual(set(policy), {'products', 'allow_implicit_invocation'})
                self.assertIsInstance(policy['products'], list)
                self.assertCountEqual(policy['products'], ['CHAT', 'CODEX'])
                self.assertIs(policy['allow_implicit_invocation'], True)
    def test_no_debug_blocker(self):
        for p in (ROOT/'skills').glob('*/SKILL.md'):
            self.assertNotIn('Do not retry here',p.read_text(encoding='utf-8'))
    def test_text_sources_utf8_lf_without_bom(self):
        files = [ROOT / name for name in ('README.md', 'AGENTS.md', 'NOTICES.md')]
        files += [p for p in (ROOT / 'skills').rglob('*')
                  if p.is_file() and p.suffix.lower() in ('.md', '.yaml', '.yml', '.svg', '.py', '.json', '.txt')]
        for p in files:
            raw = p.read_bytes()
            self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), str(p))
            self.assertNotIn(b'\r', raw, str(p))
            raw.decode('utf-8', errors='strict')
if __name__=='__main__':unittest.main()
