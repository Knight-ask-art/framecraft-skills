"""Re-sealed synthetic declarations only. No model requests or image claims."""
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'skills/lighting-design/scripts/handoff_contract.py'
SPEC = importlib.util.spec_from_file_location('handoff', SCRIPT)
contract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contract)
EXAMPLES = SCRIPT.parents[1] / 'assets/handoff-v2/examples'


class HandoffRecords(unittest.TestCase):
    def setUp(self):
        self.design, self.offer, self.plan, self.receipt = [
            contract.read(EXAMPLES / (name + '.json'))
            for name in ('handoff', 'capability', 'compile', 'not-submitted')
        ]
        self.text = (EXAMPLES / 'compiled.txt').read_bytes().decode('utf-8')

    def test_lock_id_collision_at_design_time(self):
        # Protections produce mapping IDs just like relation and context entries.
        target = self.design['scope']['protected'][0]['target']
        self.design['relations'][0]['id'] = 'lock:' + target
        with self.assertRaisesRegex(ValueError, 'E_DUPLICATE_ID: lock:'):
            contract.validate_handoff(contract.seal(self.design, 'handoff_id'))

    def test_version_contract_is_consistent_between_stages(self):
        # Use null, rather than an impossible-to-match empty execution version.
        for version in (None, 'fixture-v2', ''):
            with self.subTest(version=version):
                offer = contract.seal(dict(self.offer, model_version=version), 'record_id')
                plan = contract.seal(dict(self.plan, capability_id=offer['record_id']), 'record_id')
                if version == '':
                    with self.assertRaisesRegex(ValueError, 'E_SCHEMA'):
                        contract.check_compile(self.design, offer, plan, self.text)
                else:
                    receipt = contract.seal(dict(self.receipt, model_version=version,
                                                 compile_id=plan['record_id']), 'record_id')
                    result = contract.check_execution(self.design, offer, plan, receipt, self.text)
                    self.assertFalse(result['controlled_candidate'])

    def failed_receipt(self, trace, evidence, digest):
        self.plan['semantic_review'].update(status='accepted', reviewer='synthetic-fixture')
        plan = contract.seal(self.plan, 'record_id')
        receipt = contract.seal(dict(
            self.receipt, compile_id=plan['record_id'], status='failed',
            authorization='user_authorized', request_trace=trace,
            request_evidence=evidence, submitted_text_digest=digest,
        ), 'record_id')
        return contract.check_execution(self.design, self.offer, plan, receipt, self.text)

    def test_blank_trace_evidence(self):
        digest = self.plan['compiled_text_digest']
        for trace in ('partial', 'full'):
            with self.subTest(trace=trace):
                with self.assertRaisesRegex(ValueError, 'E_TRACE_EVIDENCE_MISSING'):
                    self.failed_receipt(trace, ' \t ', digest)

    def test_partial_trace_cannot_contradict_known_text(self):
        evidence = 'Synthetic trace only'
        for digest in (None, self.plan['compiled_text_digest']):
            result = self.failed_receipt('partial', evidence, digest)
            self.assertFalse(result['controlled_candidate'])
        with self.assertRaisesRegex(ValueError, 'E_EXECUTION_INPUT_MISMATCH'):
            self.failed_receipt('partial', evidence, contract.sha(b'earlier revision'))
