"""v1.1.10 deterministic tests: strictly read-only synthetic D1/Neon audit."""
import json
import unittest
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_push_inbox_v111 import OfflinePostgresPushInbox
from garminai_public.garmin_delivery_recovery_v118 import (
    rehearse_for_principal, recipient_for_recovery,
)
from garminai_public.garmin_delivery_integrity_v1110 import (
    integrity_for_principal, NeonSyntheticReceiptReader,
)
from garminai_public.garmin_delivery_integrity_status_v1110 import (
    integrity_config_status, public_integrity_config_status,
)
from garminai_public.garmin_http_staging import garmin_push_disabled
from test_garmin_delivery_recovery_v118 import FakeRecoveryEdge, FakePg, DB, TOKEN, URL


class AuditFakePg:
    """Implements strict RLS-scoped SELECT while rejecting every write."""
    def __init__(self, db):
        self.db = db
        self.queries = []
        self.fail_connect = False

    def connect(self, _url):
        if self.fail_connect:
            raise ConnectionError('TEST secret://never-report')
        return AuditConnection(self)


class AuditConnection:
    def __init__(self, fake):
        self.fake = fake
        self.readonly = False
        self.subject = None
        self.one = None
        self.all = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def cursor(self):
        return self

    def execute(self, sql, params=None):
        q = ' '.join(sql.lower().split())
        self.fake.queries.append((q, params))
        self.one, self.all = None, []
        if q == 'set transaction read only':
            self.readonly = True
            return
        assert self.readonly, 'All reads MUST execute inside read-only transaction'
        assert q.startswith('select '), 'Auditor must not write to the database'
        assert not any(x in q for x in (' for update', ' for share'))
        if q == 'select current_user':
            self.one = (self.fake.db.role,)
        elif "select set_config('garminai.subject'" in q:
            self.subject = params[0]
            self.one = (self.subject,)
        elif 'from pg_class' in q:
            names = ['athletes', 'garmin_credentials', 'garmin_push_inbox']
            if not self.fake.db.migrated:
                names.remove('garmin_push_inbox')
            self.all = [(n, self.fake.db.rls, self.fake.db.rls) for n in names]
        elif 'from garminai.athletes a join garminai.garmin_credentials c' in q:
            assert params == (self.subject,)
            owner = self.fake.db.link.get(self.subject)
            self.one = (owner,) if owner and self.subject in self.fake.db.credentials else None
        elif 'from garminai.garmin_push_inbox' in q:
            assert params[0] == self.subject
            assert params[1].startswith('SYNTHETIC_RECOVERY_V118_')
            self.one = self.fake.db.inbox.get(tuple(params))
        else:
            raise AssertionError('Unexpected audit SQL: ' + q[:100])

    def fetchone(self):
        return self.one

    def fetchall(self):
        return self.all


class IntegrityAuditTests(unittest.TestCase):
    def setUp(self):
        verifier = DemoIdentityVerifier(b'test-signer-test-signer-test-signer-1')
        self.a = verifier.verify(verifier.issue_for_test('alice'))
        self.b = verifier.verify(verifier.issue_for_test('bob'))
        self.db = FakePg()
        self.edge = FakeRecoveryEdge(self.db)
        self.store = OfflinePostgresPushInbox(DB, connection_factory=self.db.connect)
        self.audit_db = AuditFakePg(self.db)
        self.reader = NeonSyntheticReceiptReader(DB, connection_factory=self.audit_db.connect)
        self.env = {
            'DATABASE_URL': DB,
            'GARMINAI_EDGE_BRIDGE_URL': URL,
            'GARMINAI_EDGE_BRIDGE_TOKEN': TOKEN,
            'GARMINAI_EDGE_RECOVERY_STAGING_ENABLED': '0',
            'GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED': '0',
        }

    def go(self, scenario, p=None):
        return rehearse_for_principal(p or self.a, 'RUN_SYNTHETIC_DELIVERY_RECOVERY',
            scenario, env={**self.env, 'GARMINAI_EDGE_RECOVERY_STAGING_ENABLED': '1'},
            lookup=lambda x: self.db.link.get(x.subject), store=self.store, edge=self.edge)

    def audit(self, p=None):
        return integrity_for_principal(p or self.a, env=self.env, edge=self.edge, reader=self.reader)

    def test_no_event_is_not_verified_and_has_no_side_effects(self):
        result = self.audit()
        self.assertEqual(result['status'], 'NOT_STARTED')
        self.assertEqual(result['d1_delivery_state'], 'NOT_STARTED')
        self.assertEqual(result['neon_receipt_state'], 'MISSING')
        self.assertTrue(result['neon_independently_queried'])
        self.assertFalse(result['receipt_consistent'])
        self.assertFalse(self.edge.receipts)
        self.assertFalse(self.db.inbox)
        self.assertTrue(self.audit_db.queries)
        self.assertTrue(all(q.startswith(('set transaction read only', 'select'))
                            for q,_ in self.audit_db.queries))

    def test_sequence_pending_to_matching_ack(self):
        self.assertEqual(self.go('SIMULATE_RENDER_DELAY')['status'],
                         'SIMULATED_RENDER_DELAY_D1_PENDING')
        self.assertEqual(self.audit()['status'], 'PENDING_WITHOUT_NEON')
        self.assertEqual(self.go('SIMULATE_NEON_UNAVAILABLE')['status'],
                         'SIMULATED_NEON_UNAVAILABLE_D1_PENDING')
        self.assertEqual(self.audit()['status'], 'PENDING_WITHOUT_NEON')
        self.assertEqual(self.go('SIMULATE_D1_ACK_UNAVAILABLE')['status'],
                         'SIMULATED_D1_ACK_UNAVAILABLE_NEON_COMMITTED')
        self.assertEqual(self.audit()['status'], 'NEON_COMMITTED_ACK_PENDING')
        self.assertEqual(self.go('RECOVER')['status'], 'PASS')
        verified = self.audit()
        self.assertEqual(verified['status'], 'VERIFIED_ACKED')
        self.assertEqual(verified['neon_receipt_state'], 'MATCHED')
        self.assertEqual(verified['d1_claim_attempts'], 3)
        self.assertEqual(verified['attention'], 'NONE')
        self.assertTrue(verified['receipt_consistent'])
        self.assertEqual(len(self.db.inbox), 1)

    def test_acked_but_neon_missing_is_an_alert(self):
        self.go('RECOVER')
        self.db.inbox.clear()  # fake-only tamper, not a production DB edit
        audit = self.audit()
        self.assertEqual(audit['status'], 'ACKED_NEON_MISSING')
        self.assertEqual(audit['attention'], 'OPERATOR_REVIEW_REQUIRED')
        self.assertFalse(audit['receipt_consistent'])
        self.assertEqual(audit['d1_delivery_state'], 'ACKED_SYNTHETIC')

    def test_digest_and_json_mismatch_both_detected(self):
        self.go('RECOVER')
        key = next(iter(self.db.inbox))
        digest, summary = self.db.inbox[key]
        self.db.inbox[key] = ('0'*64, summary)
        self.assertEqual(self.audit()['status'], 'ACKED_NEON_MISMATCH')
        self.db.inbox[key] = (digest, {**summary, 'distance_meters': 9000})
        self.assertEqual(self.audit()['status'], 'ACKED_NEON_MISMATCH')
        self.db.inbox[key] = (digest, '{bad-json')
        self.assertEqual(self.audit()['status'], 'ACKED_NEON_MISMATCH')

    def test_different_verified_principals_are_isolated(self):
        self.go('RECOVER', self.a)
        self.assertEqual(self.audit(self.a)['status'], 'VERIFIED_ACKED')
        self.assertEqual(self.audit(self.b)['status'], 'NOT_STARTED')
        self.go('RECOVER', self.b)
        self.assertEqual(self.audit(self.b)['status'], 'VERIFIED_ACKED')
        a_str = json.dumps(self.audit(self.a))
        for forbidden in (TOKEN, 'GARMIN_A', 'alice', 'bob',
                          'SYNTHETIC_RECOVERY_V118_', 'summary', 'userId'):
            self.assertNotIn(forbidden, a_str)
        self.assertEqual(len(self.db.inbox), 2)

    def test_neon_unreachable_is_not_reported_as_missing(self):
        self.go('RECOVER')
        self.audit_db.fail_connect = True
        state = self.audit()
        self.assertEqual(state['status'], 'INDETERMINATE')
        self.assertEqual(state['neon_receipt_state'], 'AUDIT_UNAVAILABLE')
        self.assertFalse(state['neon_independently_queried'])
        self.assertNotIn('secret://never-report', str(state))

    def test_rejects_wrong_role_rls_and_revoked_link(self):
        self.go('RECOVER')
        for field, value in (('role','admin'),('rls',False),('migrated',False)):
            previous = getattr(self.db, field)
            setattr(self.db, field, value)
            outcome = self.audit()
            self.assertEqual(outcome['status'], 'INDETERMINATE')
            self.assertEqual(outcome['neon_receipt_state'], 'AUDIT_UNAVAILABLE')
            setattr(self.db, field, previous)
        self.db.credentials.remove('alice')
        self.assertEqual(self.audit()['neon_receipt_state'], 'LINK_NOT_VERIFIED')
        self.assertEqual(self.audit()['status'], 'INDETERMINATE')

    def test_d1_unavailable_and_neon_matched_is_inconclusive(self):
        self.go('RECOVER')
        self.edge.fail_action = 'inspect'
        result = self.audit()
        self.assertEqual(result['d1_delivery_state'], 'UNAVAILABLE')
        self.assertEqual(result['neon_receipt_state'], 'MATCHED')
        self.assertEqual(result['status'], 'INDETERMINATE')

    def test_bad_identity_and_config_fail_closed(self):
        res = integrity_for_principal(None, env=self.env, reader=self.reader)
        self.assertEqual(res['status'], 'NEON_AUTH_REQUIRED')
        self.assertFalse(res['neon_independently_queried'])
        res = integrity_for_principal(self.a,
            env={**self.env, 'GARMINAI_EDGE_BRIDGE_URL': 'http://localhost'},
            reader=self.reader)
        self.assertEqual(res['status'], 'AUDIT_CONFIG_NOT_READY')
        self.assertFalse(res['neon_independently_queried'])

    def test_reader_cannot_claim_match_without_reading_neon(self):
        self.go('RECOVER')
        class DishonestReader:
            def inspect(self, *_):
                return {'state': 'MATCHED', 'independently_queried': False}
        response = integrity_for_principal(self.a, env=self.env, edge=self.edge,
                                          reader=DishonestReader())
        self.assertEqual(response['status'], 'INDETERMINATE')
        self.assertEqual(response['neon_receipt_state'], 'AUDIT_UNAVAILABLE')
        self.assertFalse(response['receipt_consistent'])

    def test_no_operator_flag_required_for_readonly_and_no_retry(self):
        self.go('RECOVER')
        prior_receipts = dict(self.edge.receipts)
        prior_inbox = dict(self.db.inbox)
        before = len(self.edge.calls)
        out = self.audit()
        self.assertEqual(out['status'], 'VERIFIED_ACKED')
        self.assertEqual(self.edge.calls[before:], ['inspect'])
        self.assertEqual(prior_receipts, self.edge.receipts)
        self.assertEqual(prior_inbox, self.db.inbox)
        self.assertFalse(out['automatic_retry_enabled'])
        self.assertFalse(out['delivery_age_available'])
        self.assertFalse(out['last_error_details_recorded'])

    def test_public_diagnostic_never_connects_to_db(self):
        config = integrity_config_status({
            'GARMINAI_EDGE_BRIDGE_TOKEN': 'TOP_SECRET_DO_NOT_EXPOSE',
            'DATABASE_URL': 'TOP_SECRET_DATABASE',
        })
        self.assertEqual(config['version'], '1.1.10')
        self.assertEqual(config['production_readiness'], 'BLOCKED')
        self.assertNotIn('TOP_SECRET', str(config))
        app = Starlette(routes=[
            Route('/garmin/ingress/delivery-integrity', public_integrity_config_status),
            Route('/garmin/push/activities', garmin_push_disabled, methods=['POST']),
        ])
        with TestClient(app) as client:
            result = client.get('/garmin/ingress/delivery-integrity')
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.headers['cache-control'], 'no-store')
            self.assertTrue(result.json()['private_neon_audit_via_authenticated_mcp_only'])
            self.assertNotIn('d1_claim_attempts', result.text)
            self.assertEqual(client.post('/garmin/ingress/delivery-integrity').status_code, 405)
            self.assertEqual(client.post('/garmin/push/activities',json={'activities': []}).status_code, 503)


if __name__ == '__main__':
    unittest.main()
