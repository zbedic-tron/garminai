"""v1.1.21 no-input HTTP and subject-scoped MCP adapter simulations."""
import unittest
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient
from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_negative_canary_http_v1121 import (
    public_negative_canary_report, public_negative_canary_status, negative_canary_for_principal,
)
from test_garmin_cross_layer_audit_v1120 import baseline


def mock_snapshots(fixture):
    from contextlib import ExitStack
    stack=ExitStack()
    stack.enter_context(patch('garminai_public.garmin_production_lock_v1117.public_lockdown_report',
                              return_value=fixture['lockdown']))
    stack.enter_context(patch('garminai_public.garmin_release_gate_http_v1118.public_release_gate_report',
                              return_value=fixture['release_gate']))
    stack.enter_context(patch('garminai_public.garmin_sender_evidence_readiness_v1119.public_evidence_readiness_report',
                              return_value=fixture['evidence_readiness']))
    return stack


def synthetic_principal():
    v=DemoIdentityVerifier(b'v1121-canary-test-only-key-not-production-1234567890')
    return v.verify(v.issue_for_test('fictional-canary-operator'))


class OfflineCanaryHTTPTests(unittest.TestCase):
    def test_public_route_is_no_input_get_only(self):
        fixture=baseline()
        app=Starlette(routes=[Route('/garmin/ingress/negative-canaries', public_negative_canary_status)])
        with mock_snapshots(fixture), TestClient(app) as client:
            response=client.get('/garmin/ingress/negative-canaries')
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.headers['cache-control'],'no-store')
            self.assertEqual(response.headers['x-content-type-options'],'nosniff')
            self.assertEqual(response.json()['status'],'CANARY_MATRIX_PASS')
            self.assertEqual(response.json()['negative_canaries_rejected'],36)
            spoof=client.get('/garmin/ingress/negative-canaries?verified=6&production=READY',headers={
                'X-Garmin-Signature':'FAKE_SIGNATURE', 'Authorization':'Bearer FAKE_TOKEN',
                'CF-Connecting-IP':'203.0.113.61',
            })
            self.assertEqual(spoof.json(),response.json())
            self.assertNotIn('FAKE_SIGNATURE',spoof.text)
            self.assertEqual(client.post('/garmin/ingress/negative-canaries').status_code,405)
            self.assertEqual(client.put('/garmin/ingress/negative-canaries').status_code,405)

    def test_missing_principal_rejected_without_case_details(self):
        for bad in (None,{},'fake',12,object()):
            with self.subTest(value=type(bad).__name__):
                r=negative_canary_for_principal(bad)
                self.assertEqual(r['status'],'AUTH_REQUIRED')
                self.assertFalse(r['authenticated_mcp'])
                self.assertFalse(r['subject_scoped'])
                self.assertNotIn('failed_case_ids',r)
                self.assertEqual(r['production_readiness'],'BLOCKED')

    def test_subject_scoped_report_is_readonly(self):
        fixture=baseline()
        with mock_snapshots(fixture):
            r=negative_canary_for_principal(synthetic_principal())
        self.assertTrue(r['authenticated_mcp'])
        self.assertTrue(r['subject_scoped'])
        self.assertTrue(r['read_only'])
        self.assertTrue(r['garmin_endpoint_configuration_should_remain_disabled'])
        self.assertEqual(r['status'],'CANARY_MATRIX_PASS')
        self.assertEqual(r['negative_canaries_rejected'],36)
        self.assertEqual(r['evidence_gates_verified'],0)
        self.assertEqual(r['production_readiness'],'BLOCKED')

    def test_source_failure_is_fail_closed_and_redacted(self):
        with patch('garminai_public.garmin_production_lock_v1117.public_lockdown_report',
                   side_effect=RuntimeError('SECRET_REAL_ACCOUNT_TOKEN')):
            r=public_negative_canary_report()
        self.assertEqual(r['status'],'CANARY_MATRIX_REVIEW_REQUIRED')
        self.assertIn('UPSTREAM_OFFLINE_SNAPSHOT_UNAVAILABLE',r['error_codes'])
        self.assertEqual(r['negative_canaries_rejected'],0)
        self.assertNotIn('SECRET_REAL_ACCOUNT_TOKEN',str(r))
        self.assertEqual(r['production_readiness'],'BLOCKED')


if __name__ == '__main__': unittest.main()
