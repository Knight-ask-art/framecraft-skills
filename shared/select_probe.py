"""Extract exactly one authored prompt. Never generate media or infer tool isolation."""
import sys
import argparse
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Only the repository entry point spans both packages. An installed script
# must never fall back to its neighbours or the caller's working directory.
if HERE.name == 'shared':
    CATALOGS = tuple(HERE.parent / 'skills' / name / 'assets/probes.json'
                     for name in ('realistic-human-skin', 'realistic-photography'))
else:
    CATALOGS = (HERE.parent / 'assets/probes.json',)


def read_catalog(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or not data or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k,v in data.items()):
        raise ValueError('invalid probe catalog')
    return data


def load():
    cases = {}
    for path in CATALOGS:
        catalog = read_catalog(path)
        if not cases.keys().isdisjoint(catalog):
            raise ValueError('duplicate case ID across probe catalogs')
        cases.update(catalog)
    return cases


def select(case_id):
    cases = load()
    if case_id not in cases:
        raise ValueError('select one exact case ID')
    return cases[case_id].strip()

class Tests(unittest.TestCase):
    def test_exact_selection(self):
        for key,value in load().items(): self.assertEqual(select(key),value.strip())
    def test_invalid_or_multiple(self):
        for key in ('', 'all', ','.join(load()), '../probes'):
            with self.assertRaises(ValueError): select(key)
    def test_no_review_labels(self):
        for key in load():
            result=select(key)
            self.assertNotIn(key,result)
            self.assertNotIn('通过',result)
            self.assertNotIn('Skill',result)
            self.assertNotIn('拼图',result)
    def test_independent_case(self):
        # H12 and P12 deliberately share some prompts, but not case IDs.
        for path in CATALOGS:
            values = [value.strip() for value in read_catalog(path).values()]
            self.assertEqual(len(values), len(set(values)))

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    if sys.argv[1:] == ['--self-test']:
        unittest.main(argv=[sys.argv[0]])
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument('case_id',nargs='?')
        parser.add_argument('--list',action='store_true',help='case IDs only; planning, not image prompt')
        args=parser.parse_args()
        if args.list and args.case_id: parser.error('choose --list or a single case ID')
        try:
            print('\n'.join(sorted(load())) if args.list else select(args.case_id))
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
