"""v1.1.21 fixed in-memory negative canaries; no external services."""
import copy
import unittest
from pathlib import Path
from unittest.mock import patch

from garminai_public.garmin_negative_canary_matrix_v1121 import (
    VERSION, MODE, CANARIES, inspect_negative_canary_matrix,
)
from test_garmin_cross_layer_audit_v1120 import baseline


class OfflineCanaryMatrixTests(unittest.TestCase):
    def test_fixed_catalog_is_unique_complete_and_readonly(self):
        self.assertEqual(VERSION, '1.1.21')
        self.assertEqual(len(CANARIES), 36)
        self.assertEqual(len({entry[0] for entry in CANARIES}), 36)
        self.assertTrue(all(len(entry) == 5 for entry in CANARIES))
        self.assertTrue(all(entry[1] in {'set', 'delete', 'copy', 'swap', 'append'} for entry in CANARIES))
        self.assertTrue(all(entry[4].isupper() for entry in CANARIES))

    def test_unmodified_offline_baseline_passes_all_36_canaries(self):
        snapshot = baseline()
        unchanged = copy.deepcopy(snapshot)
        r = inspect_negative_canary_matrix(snapshot)
        self.assertEqual(snapshot, unchanged, 'canaries must mutate copies only')
        self.assertEqual(r['mode'], MODE)
        self.assertEqual(r['status'], 'CANARY_MATRIX_PASS', r)
        self.assertTrue(r['baseline_consistent'])
        self.assertEqual(r['negative_canaries_rejected'], 36)
        self.assertEqual(r['negative_canaries_total'], 36)
        self.assertEqual(r['failed_case_ids'], [])
        self.assertEqual(r['error_codes'], [])
        self.assertEqual(r['production_readiness'], 'BLOCKED')
        self.assertEqual(r['evidence_gates_verified'], 0)
        self.assertFalse(r['garmin_sender_authenticated'])
        self.assertFalse(r['real_garmin_payloads_used'])
        self.assertFalse(r['live_garmin_push_enabled'])
        self.assertFalse(r['real_http_requests_tested'])

    def test_repeated_report_is_deterministic(self):
        sample=baseline()
        self.assertEqual(inspect_negative_canary_matrix(sample), inspect_negative_canary_matrix(sample))

    def test_invalid_inputs_cannot_pass_or_echo_sensitive_content(self):
        for invalid in (None, {}, {'lockdown': {'secret':'DO_NOT_LOG'}},
                        'PRIVATE_FAKE_TOKEN', b'SECRET', [], True, 19):
            with self.subTest(type=type(invalid).__name__):
                r = inspect_negative_canary_matrix(invalid)
                self.assertEqual(r['status'], 'CANARY_MATRIX_REVIEW_REQUIRED')
                self.assertIn('BASELINE_NOT_CONSISTENT', r['error_codes'])
                self.assertEqual(r['production_readiness'], 'BLOCKED')
                self.assertEqual(r['evidence_gates_verified'], 0)
                self.assertFalse(r['live_garmin_push_enabled'])
                self.assertNotIn('PRIVATE_FAKE_TOKEN', str(r))
                self.assertNotIn('DO_NOT_LOG', str(r))

    def test_real_baseline_drift_forces_failure_even_when_canaries_detected(self):
        s=baseline()
        s['lockdown']['garmin_sender_authenticated']=True
        r=inspect_negative_canary_matrix(s)
        self.assertFalse(r['baseline_consistent'])
        self.assertEqual(r['status'], 'CANARY_MATRIX_REVIEW_REQUIRED')
        self.assertIn('BASELINE_NOT_CONSISTENT', r['error_codes'])
        self.assertFalse(r['garmin_sender_authenticated'])

    def test_detector_replaced_by_always_pass_is_detected(self):
        fake={'status': 'CROSS_LAYER_CONSISTENT', 'cross_layer_consistency_passed': True,
              'error_codes': [], 'production_readiness': 'BLOCKED',
              'live_garmin_push_enabled': False, 'garmin_sender_authenticated': False,
              'evidence_gates_verified': 0, 'read_only': True}
        with patch('garminai_public.garmin_negative_canary_matrix_v1121.inspect_cross_layer_snapshots', return_value=fake):
            result=inspect_negative_canary_matrix(baseline())
        self.assertEqual(result['negative_canaries_rejected'], 0)
        self.assertEqual(len(result['failed_case_ids']), 36)
        self.assertEqual(result['status'], 'CANARY_MATRIX_REVIEW_REQUIRED')
        self.assertIn('NEGATIVE_CANARY_REJECTION_DRIFT', result['error_codes'])
        self.assertEqual(result['production_readiness'], 'BLOCKED')

    def test_detector_exception_is_redacted(self):
        with patch('garminai_public.garmin_negative_canary_matrix_v1121.inspect_cross_layer_snapshots',
                   side_effect=RuntimeError('PRODUCTION_PRIVATE_SECRET')):
            result=inspect_negative_canary_matrix(baseline())
        self.assertEqual(result['status'], 'CANARY_MATRIX_REVIEW_REQUIRED')
        self.assertIn('BASELINE_INSPECTION_UNAVAILABLE',result['error_codes'])
        self.assertNotIn('PRODUCTION_PRIVATE_SECRET',str(result))

    def test_source_registration_and_immutability_of_push_handlers(self):
        root=Path(__file__).resolve().parents[1]
        http=(root/'garminai_public/http_server.py').read_text(encoding='utf-8')
        mcp=(root/'garminai_public/mcp_oauth_demo.py').read_text(encoding='utf-8')
        self.assertEqual(http.count('"version":"1.1.21"'),2)
        self.assertIn('Route("/garmin/ingress/negative-canaries", public_negative_canary_status)', http)
        self.assertIn('Middleware(GarminPushLockdown)',http)
        self.assertIn('require_release_gate_pass()',http)
        self.assertEqual(http.count('garmin_push_disabled, methods=["POST"]'),7)
        self.assertIn('def get_garmin_negative_canary_matrix(ctx: Context)',mcp)
        self.assertIn('return negative_canary_from_context(ctx)',mcp)


if __name__ == '__main__': unittest.main()
