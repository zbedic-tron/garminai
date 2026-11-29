"""v1.1.20 read-only HTTP/MCP adapter tests, synthetic verified identities."""
import unittest
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_cross_layer_audit_http_v1120 import (
    public_cross_layer_audit_report, public_cross_layer_audit_status,
    cross_layer_audit_for_principal,
)
from test_garmin_cross_layer_audit_v1120 import baseline


def synthetic_principal():
    v = DemoIdentityVerifier(b"v1120-fixture-only-subject-secret-not-production-12345678")
    return v.verify(v.issue_for_test("fictional-auditor"))


class CrossLayerHTTPTests(unittest.TestCase):
    def test_public_get_is_static_and_never_changes_by_spoofed_headers(self):
        fixture = baseline()
        app = Starlette(routes=[Route('/garmin/ingress/cross-layer-audit', public_cross_layer_audit_status)])
        with patch('garminai_public.garmin_production_lock_v1117.public_lockdown_report', return_value=fixture['lockdown']), \
             patch('garminai_public.garmin_release_gate_http_v1118.public_release_gate_report', return_value=fixture['release_gate']), \
             patch('garminai_public.garmin_sender_evidence_readiness_v1119.public_evidence_readiness_report', return_value=fixture['evidence_readiness']):
            with TestClient(app) as c:
                response = c.get('/garmin/ingress/cross-layer-audit')
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers['cache-control'], 'no-store')
                self.assertEqual(response.headers['x-content-type-options'], 'nosniff')
                self.assertEqual(response.json()['version'], '1.1.20')
                self.assertEqual(response.json()['status'], 'CROSS_LAYER_CONSISTENT')
                tampered = c.get('/garmin/ingress/cross-layer-audit?production=READY&verified=6', headers={
                    'Authorization': 'Bearer FAKE', 'X-Garmin-Signature': 'fake',
                    'CF-Connecting-IP': '203.0.113.17',
                })
                self.assertEqual(tampered.json(), response.json())
                self.assertNotIn('FAKE', tampered.text)
                self.assertNotIn('203.0.113', tampered.text)
                self.assertEqual(c.post('/garmin/ingress/cross-layer-audit').status_code, 405)
                self.assertEqual(c.put('/garmin/ingress/cross-layer-audit').status_code, 405)

    def test_mcp_rejects_unverified_principal_without_layer_details(self):
        for value in (None, {}, 'fake-subject', 1, object()):
            with self.subTest(value=type(value).__name__):
                r = cross_layer_audit_for_principal(value)
                self.assertEqual(r['status'], 'AUTH_REQUIRED')
                self.assertFalse(r['authenticated_mcp'])
                self.assertFalse(r['subject_scoped'])
                self.assertNotIn('layer_checks', r)
                self.assertEqual(r['production_readiness'], 'BLOCKED')

    def test_verified_mcp_is_bounded_and_read_only(self):
        fixture = baseline()
        with patch('garminai_public.garmin_production_lock_v1117.public_lockdown_report', return_value=fixture['lockdown']), \
             patch('garminai_public.garmin_release_gate_http_v1118.public_release_gate_report', return_value=fixture['release_gate']), \
             patch('garminai_public.garmin_sender_evidence_readiness_v1119.public_evidence_readiness_report', return_value=fixture['evidence_readiness']):
            r = cross_layer_audit_for_principal(synthetic_principal())
        self.assertTrue(r['authenticated_mcp'])
        self.assertTrue(r['subject_scoped'])
        self.assertTrue(r['read_only'])
        self.assertEqual(r['status'], 'CROSS_LAYER_CONSISTENT')
        self.assertEqual(r['evidence_gates_verified'], 0)
        self.assertTrue(r['garmin_endpoint_configuration_should_remain_disabled'])
        self.assertFalse(r['real_garmin_activities_used'])

    def test_read_failure_does_not_echo_exception_secrets(self):
        with patch('garminai_public.garmin_production_lock_v1117.public_lockdown_report',
                   side_effect=RuntimeError('MY_SENSITIVE_PASSWORD')):
            r = public_cross_layer_audit_report()
        self.assertEqual(r['status'], 'CROSS_LAYER_DRIFT_REVIEW_REQUIRED')
        self.assertIn('UPSTREAM_OFFLINE_SNAPSHOT_UNAVAILABLE', r['error_codes'])
        self.assertNotIn('MY_SENSITIVE_PASSWORD', str(r))
        self.assertEqual(r['production_readiness'], 'BLOCKED')

    def test_malformed_upstream_report_never_claims_success(self):
        fixture = baseline()
        with patch('garminai_public.garmin_production_lock_v1117.public_lockdown_report', return_value=fixture['lockdown']), \
             patch('garminai_public.garmin_release_gate_http_v1118.public_release_gate_report', return_value=fixture['release_gate']), \
             patch('garminai_public.garmin_sender_evidence_readiness_v1119.public_evidence_readiness_report', return_value={"status": "READY"}):
            r = public_cross_layer_audit_report()
        self.assertEqual(r['status'], 'CROSS_LAYER_DRIFT_REVIEW_REQUIRED')
        self.assertEqual(r['production_readiness'], 'BLOCKED')
        self.assertFalse(r['garmin_sender_authenticated'])


if __name__ == "__main__":
    unittest.main()
