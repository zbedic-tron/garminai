"""v1.1.13 offline threat scenarios; no live Garmin sender, IP list or secrets."""
import json
from pathlib import Path
import unittest

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_sender_trust_v1113 import (
    VERSION, EVIDENCE_GATES, public_sender_trust_report, public_sender_trust,
    sender_trust_for_principal, offline_source_claim_probe,
)
from garminai_public.garmin_http_staging import garmin_push_disabled
from garminai_public.garmin_operational_readiness_v1112 import MUTATION_FLAGS


def verified():
    identity=DemoIdentityVerifier(b'v1113-offline-internal-test-hmac-secret-777')
    return identity.verify(identity.issue_for_test('test-principal'))


class TestSenderTrust(unittest.TestCase):
    def test_public_report_remains_blocked(self):
        r=public_sender_trust_report({})
        self.assertEqual(r['version'], '1.1.13')
        self.assertEqual(r['production_readiness'], 'BLOCKED')
        self.assertFalse(r['garmin_push_enabled'])
        self.assertFalse(r['private_live_beta_authorized'])
        self.assertFalse(r['sender_authentication_verified'])
        self.assertFalse(r['all_sender_evidence_gates_verified'])
        self.assertEqual(len(r['pending_evidence_gates']), len(EVIDENCE_GATES))
        self.assertFalse(r['http_forwarded_headers_prove_sender'])
        self.assertFalse(r['socket_ip_or_cidr_alone_proves_sender'])
        self.assertFalse(r['oauth_user_link_proves_webhook_sender'])
        self.assertEqual(r['signature_scheme_available_from_public_docs'], 'NOT_ESTABLISHED')

    def test_arbitrary_environment_cannot_certify_garmin(self):
        fake = {k:'1' for k in MUTATION_FLAGS}
        fake.update({'GARMINAI_GARMIN_PUSH_ENABLED':'1',
                     'GARMIN_SENDER_AUTHENTICATION_VERIFIED':'1',
                     'GARMINAI_TRUST_CLOUDFLARE_IP':'1',
                     'GARMIN_PUSH_WEBHOOK_HMAC_SECRET':'DO_NOT_ECHO',
                     'DATABASE_URL':'TOP_SECRET'})
        r=public_sender_trust_report(fake)
        self.assertTrue(r['operator_configuration_review_required'])
        self.assertFalse(r['sender_authentication_verified'])
        self.assertFalse(r['garmin_push_enabled'])
        self.assertEqual(r['production_readiness'], 'BLOCKED')
        self.assertNotIn('DO_NOT_ECHO',json.dumps(r))
        self.assertNotIn('TOP_SECRET',json.dumps(r))
        self.assertFalse(r['legacy_live_push_request_absent'])

    def test_noncanonical_staging_flag_requests_review(self):
        e={MUTATION_FLAGS[0]:'false'}
        r=public_sender_trust_report(e)
        self.assertTrue(r['operator_configuration_review_required'])
        self.assertFalse(r['operator_synthetic_test_flags_disabled'])

    def test_unauthenticated_private_read_is_denied(self):
        for p in (None, '', {'subject':'fake'}, object()):
            with self.subTest(p=type(p).__name__):
                r=sender_trust_for_principal(p)
                self.assertEqual(r['status'],'AUTH_REQUIRED')
                self.assertFalse(r['subject_scoped'])
                self.assertFalse(r['private_live_beta_authorized'])

    def test_verified_mcp_audit_is_read_only_and_blocked(self):
        r=sender_trust_for_principal(verified(),env={})
        self.assertEqual(r['status'],'REVIEW_REQUIRED')
        self.assertTrue(r['subject_scoped'])
        self.assertTrue(r['read_only'])
        self.assertEqual(r['attention'],'OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED')
        self.assertFalse(r['neon_independently_queried'])
        self.assertTrue(r['live_webhook_ack_not_authorized'])
        self.assertTrue(r['garmin_endpoint_configuration_should_remain_disabled'])
        self.assertFalse(r['garmin_push_enabled'])

    def test_verified_mcp_flags_request_operator_review(self):
        e={MUTATION_FLAGS[0]:'1'}
        r=sender_trust_for_principal(verified(),env=e)
        self.assertEqual(r['attention'],'RESTORE_TEST_FLAGS_TO_ZERO')
        self.assertFalse(r['sender_authentication_verified'])

    def test_cidr_match_is_not_authentication(self):
        a=offline_source_claim_probe({'client':('203.0.113.88',5044)},[],reference_ranges=['203.0.113.0/24'])
        self.assertTrue(a['socket_cidr_match_only'])
        self.assertFalse(a['sender_authenticated'])
        self.assertFalse(a['live_ingress_allowed'])
        self.assertEqual(a['status'],'BLOCKED')
        self.assertEqual(a['reason'],'SOCKET_CIDR_MATCH_IS_NOT_AUTHENTICATION')

    def test_forwarded_header_spoof_is_not_authentication(self):
        h=[(b'x-forwarded-for',b'203.0.113.77'),
           (b'cf-connecting-ip',b'203.0.113.77'),
           (b'true-client-ip',b'203.0.113.77'),
           (b'authorization',b'Bearer FAKE')]
        a=offline_source_claim_probe({'client':('198.51.100.99',443)},h,reference_ranges=['203.0.113.0/24'])
        self.assertTrue(a['proxy_headers_present'])
        self.assertFalse(a['sender_authenticated'])
        self.assertFalse(a['socket_cidr_match_only'])
        self.assertNotIn('203.0.113',json.dumps(a))
        self.assertNotIn('FAKE',json.dumps(a))

    def test_even_matching_peer_with_headers_does_not_authenticate(self):
        a=offline_source_claim_probe({'client':('203.0.113.15',443)},[(b'x-forwarded-for',b'198.51.100.1')],
                                     reference_ranges=['203.0.113.0/24'])
        self.assertTrue(a['socket_cidr_match_only'])
        self.assertTrue(a['proxy_headers_present'])
        self.assertFalse(a['sender_authenticated'])
        self.assertEqual(a['reason'],'PROXY_PROVENANCE_UNVERIFIED')

    def test_socket_missing_or_malformed_fails_closed(self):
        for scope in ({},{'client':('garmin.example',443)}, {'client':None}, {'client':('not-ip',9)}):
            with self.subTest(scope=scope):
                r=offline_source_claim_probe(scope,[])
                self.assertEqual(r['reason'],'NO_VALID_SOCKET_PEER')
                self.assertFalse(r['sender_authenticated'])

    def test_signature_header_presence_not_proof(self):
        r=offline_source_claim_probe({'client':('198.51.100.10',443)},
            [(b'x-garmin-signature',b'fake'),(b'authorization',b'Bearer fake')])
        self.assertFalse(r['sender_authenticated'])
        self.assertEqual(r['status'],'BLOCKED')

    def test_public_endpoint_no_write_or_private_status(self):
        app=Starlette(routes=[Route('/garmin/ingress/sender-trust',public_sender_trust)])
        with TestClient(app) as c:
            get=c.get('/garmin/ingress/sender-trust')
            self.assertEqual(get.status_code,200)
            self.assertEqual(get.headers['cache-control'],'no-store')
            self.assertEqual(get.headers['x-content-type-options'],'nosniff')
            self.assertFalse(get.json()['private_live_beta_authorized'])
            self.assertNotIn('subject_scoped',get.json())
            self.assertEqual(c.post('/garmin/ingress/sender-trust',content=b'{}').status_code,405)

    def test_every_existing_public_push_post_is_still_503(self):
        names=('activities','activity-details','activity-files',
               'manually-updated','moveiq','deregistrations','permissions-change')
        app=Starlette(routes=[Route('/garmin/push/'+n,garmin_push_disabled,methods=['POST']) for n in names])
        with TestClient(app) as c:
            for name in names:
                for headers in ({}, {'x-forwarded-for':'203.0.113.12',
                                     'cf-connecting-ip':'203.0.113.12'},
                                {'authorization':'Bearer fake',
                                 'x-garmin-signature':'fake'}):
                    with self.subTest(name=name,headers=headers):
                        r=c.post('/garmin/push/'+name,headers=headers,
                                 content=b'{"fake":"Garmin"}')
                        self.assertEqual(r.status_code,503)
                        self.assertEqual(r.json()['error'],'garmin_push_not_enabled')
                        self.assertNotIn('fake',r.text.lower())

    def test_new_mcp_registered_and_http_routes_remain_disabled(self):
        project=Path(__file__).resolve().parents[1]
        mcp=(project/'garminai_public/mcp_oauth_demo.py').read_text()
        server=(project/'garminai_public/http_server.py').read_text()
        self.assertIn('def get_garmin_sender_trust_audit(ctx: Context)',mcp)
        self.assertIn('Route("/garmin/ingress/sender-trust", public_sender_trust)',server)
        self.assertIn('"version":"1.1.20"',server)
        for name in ('activities','activity-details','activity-files',
                     'manually-updated','moveiq','deregistrations','permissions-change'):
            self.assertIn('Route("/garmin/push/'+name+'", garmin_push_disabled',server)

    def test_no_garmin_sensitive_ranges_in_repo(self):
        code=(Path(__file__).resolve().parents[1]/'garminai_public/garmin_sender_trust_v1113.py').read_text()
        for bad in ('get_garmin_activities','get_real_activities','DATABASE_URL=','GARMINDASH','ip_allowlist_secret'):
            self.assertNotIn(bad,code)
        self.assertFalse(public_sender_trust_report({})['new_cloudflare_worker_deploy_required'])
        self.assertFalse(public_sender_trust_report({})['new_neon_migration_required'])

if __name__=='__main__':
    unittest.main()
