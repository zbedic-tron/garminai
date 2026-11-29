"""v1.1.14 synthetic-only offline evidence contract checks (no Garmin data)."""
import json
import unittest
from pathlib import Path

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_sender_trust_v1113 import EVIDENCE_GATES
from garminai_public.garmin_operational_readiness_v1112 import MUTATION_FLAGS
from garminai_public.garmin_http_staging import garmin_push_disabled
from garminai_public.garmin_sender_evidence_v1114 import (
    VERSION, MODE, GATE_EVIDENCE, public_evidence_report,
    public_sender_evidence, evidence_for_principal,
)


def verified():
    verifier = DemoIdentityVerifier(b'v1114-independent-fake-fixture-secret-12345')
    return verifier.verify(verifier.issue_for_test('fictional-v1114-principal'))


class TestSenderEvidence(unittest.TestCase):
    def test_v1114_version(self):
        self.assertEqual(VERSION, '1.1.14')

    def test_mode_read_only(self):
        self.assertEqual(public_evidence_report({})['mode'], MODE)
        self.assertTrue(public_evidence_report({})['read_only'])

    def test_exact_six_gates_same_as_v1113(self):
        self.assertEqual(tuple(GATE_EVIDENCE), EVIDENCE_GATES)
        self.assertEqual(len(GATE_EVIDENCE), 6)

    def test_all_evidence_remains_pending(self):
        self.assertEqual({x['verification'] for x in public_evidence_report({})['evidence_gates']}, {'PENDING'})

    def test_gate_requirements_are_distinct(self):
        self.assertEqual(len(set(GATE_EVIDENCE.values())), 6)

    def test_no_unknown_positive_mechanism(self):
        self.assertEqual(public_evidence_report({})['official_partner_sender_mechanism'], 'NOT_ESTABLISHED')

    def test_unknown_sender_provenance_fails_closed(self):
        self.assertEqual(public_evidence_report({})['sender_provenance'], 'NOT_VERIFIED')

    def test_edge_does_not_imply_sender(self):
        self.assertEqual(public_evidence_report({})['trusted_edge_origin'], 'NOT_VERIFIED')

    def test_durable_ack_not_validated(self):
        self.assertEqual(public_evidence_report({})['durable_live_ack_deadline'], 'NOT_VALIDATED')

    def test_user_consent_not_validated(self):
        self.assertEqual(public_evidence_report({})['garmin_user_consent_binding'], 'NOT_VALIDATED')

    def test_ai_contract_pending(self):
        self.assertEqual(public_evidence_report({})['ai_third_party_contract_review'], 'PENDING')

    def test_production_never_ready(self):
        self.assertEqual(public_evidence_report({})['production_readiness'], 'BLOCKED')

    def test_private_live_beta_not_authorized(self):
        self.assertFalse(public_evidence_report({})['private_live_beta_authorized'])

    def test_no_push_or_real_activities_or_ai_or_retry(self):
        r = public_evidence_report({})
        for key in ('garmin_push_enabled', 'real_garmin_activities_used',
                    'ai_data_sharing_enabled', 'automatic_retry_enabled'):
            with self.subTest(key=key):
                self.assertFalse(r[key])

    def test_no_new_migrations_or_cloudflare_deploy(self):
        r = public_evidence_report({})
        for key in ('new_neon_migration_required', 'new_cloudflare_migration_required',
                    'new_cloudflare_worker_deploy_required'):
            self.assertFalse(r[key])

    def test_untrusted_environment_cannot_override(self):
        flags = {key: '1' for key in MUTATION_FLAGS}
        flags.update({'GARMIN_SENDER_AUTHENTICATION_VERIFIED': '1',
                      'GARMIN_PUSH_WEBHOOK_HMAC_SECRET': 'SECRET_NEVER_ECHO',
                      'DATABASE_URL': 'SECRET_DATABASE_NEVER_ECHO',
                      'GARMINAI_GARMIN_PUSH_ENABLED': '1'})
        r = public_evidence_report(flags)
        self.assertTrue(r['operator_configuration_review_required'])
        self.assertEqual(r['attention'], 'RESTORE_TEST_FLAGS_TO_ZERO')
        self.assertEqual(r['production_readiness'], 'BLOCKED')
        self.assertFalse(r['all_sender_evidence_gates_verified'])
        self.assertNotIn('SECRET_NEVER_ECHO', json.dumps(r))
        self.assertNotIn('SECRET_DATABASE_NEVER_ECHO', json.dumps(r))

    def test_faked_oauth_principal_rejected(self):
        for p in (None, object(), {'sub': 'fake'}, 'fictional'):
            with self.subTest(type=type(p).__name__):
                r = evidence_for_principal(p, env={})
                self.assertEqual(r['status'], 'AUTH_REQUIRED')
                self.assertFalse(r['subject_scoped'])
                self.assertFalse(r['authenticated_mcp'])

    def test_verified_private_remains_review_required(self):
        r = evidence_for_principal(verified(), env={})
        self.assertTrue(r['authenticated_mcp'])
        self.assertTrue(r['subject_scoped'])
        self.assertEqual(r['status'], 'REVIEW_REQUIRED')
        self.assertEqual(r['attention'], 'OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED')
        self.assertFalse(r['neon_independently_queried'])
        self.assertTrue(r['live_webhook_ack_not_authorized'])

    def test_verified_private_flags_must_be_disabled(self):
        r = evidence_for_principal(verified(), env={MUTATION_FLAGS[0]: '1'})
        self.assertEqual(r['attention'], 'RESTORE_TEST_FLAGS_TO_ZERO')
        self.assertEqual(r['production_readiness'], 'BLOCKED')

    def test_public_endpoint_no_user_context(self):
        app = Starlette(routes=[Route('/garmin/ingress/sender-evidence', public_sender_evidence)])
        with TestClient(app) as c:
            response = c.get('/garmin/ingress/sender-evidence')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['cache-control'], 'no-store')
            self.assertEqual(response.headers['x-content-type-options'], 'nosniff')
            self.assertNotIn('subject_scoped', response.json())
            self.assertNotIn('authenticated_mcp', response.json())
            self.assertEqual(c.post('/garmin/ingress/sender-evidence').status_code, 405)

    def test_public_stays_blocked_for_spoofed_headers(self):
        app = Starlette(routes=[Route('/garmin/ingress/sender-evidence', public_sender_evidence)])
        with TestClient(app) as c:
            res = c.get('/garmin/ingress/sender-evidence', headers={
                'X-Forwarded-For': '203.0.113.10', 'CF-Connecting-IP': '203.0.113.10',
                'X-Garmin-Signature': 'fictional', 'Authorization': 'Bearer fake'})
        self.assertEqual(res.json()['production_readiness'], 'BLOCKED')
        self.assertEqual(res.json()['sender_provenance'], 'NOT_VERIFIED')
        self.assertNotIn('203.0.113.10', res.text)

    def test_existing_live_push_remains_503(self):
        names = ('activities', 'activity-details', 'activity-files',
                 'manually-updated', 'moveiq', 'deregistrations', 'permissions-change')
        app = Starlette(routes=[Route('/garmin/push/' + n,
                                     garmin_push_disabled, methods=['POST']) for n in names])
        with TestClient(app) as c:
            for n in names:
                response = c.post('/garmin/push/' + n, json={'test': 'FICTIONAL'})
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json()['error'], 'garmin_push_not_enabled')

    def test_mcp_and_http_wiring(self):
        root = Path(__file__).resolve().parents[1]
        srv = (root / 'garminai_public/http_server.py').read_text()
        mcp = (root / 'garminai_public/mcp_oauth_demo.py').read_text()
        self.assertIn('Route("/garmin/ingress/sender-evidence", public_sender_evidence)', srv)
        self.assertIn('def get_garmin_sender_evidence_contract(ctx: Context)', mcp)
        self.assertIn('"version":"1.1.19"', srv)
        self.assertIn('Route("/garmin/push/activities", garmin_push_disabled', srv)


if __name__ == '__main__':
    unittest.main()
