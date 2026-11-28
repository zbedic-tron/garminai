"""v1.1.12: strict read-only synthetic operational checklist; offline only."""
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_operational_readiness_v1112 import (
    MUTATION_FLAGS, LEGACY_LIVE_FLAG, _operator_state, _integrity_state,
    _monitor_state, public_operational_report, public_operational_readiness,
    operational_for_principal,
)
from garminai_public.garmin_http_staging import garmin_push_disabled


def verified():
    v = DemoIdentityVerifier(b'garminai-v1112-only-offline-secret-123')
    return v.verify(v.issue_for_test('one'))


def integrity_good(*_args, **_kwargs):
    return {'status':'VERIFIED_ACKED','neon_independently_queried':True,
            'receipt_consistent':True,'d1_delivery_state':'ACKED_SYNTHETIC',
            'neon_receipt_state':'MATCHED', 'd1_claim_attempts':3}


def monitor_good(*_args, **_kwargs):
    return {'status':'OK','delivery_state':'ACKED_SYNTHETIC',
            'd1_acknowledged':True,'d1_claim_attempts':3,
            'remaining_attempts':1,'age_bucket':'UNDER_30M',
            'attention':'NONE','last_failure_code':'SIMULATED_D1_ACK_UNAVAILABLE',
            'history':[{'action':'ACK','code':'NONE','attempt':3}]}


class TestOperationalReadiness(unittest.TestCase):
    def setUp(self):
        self.user=verified()
        self.env={flag:'0' for flag in MUTATION_FLAGS}
        self.env[LEGACY_LIVE_FLAG]='0'

    def call(self, **kw):
        return operational_for_principal(self.user, env=self.env,
                 monitor=kw.get('monitor',monitor_good),
                 integrity=kw.get('integrity',integrity_good))

    def test_all_green_is_laboratory_only(self):
        r=self.call()
        self.assertEqual(r['status'],'OK')
        self.assertEqual(r['operational_state'],'SYNTHETIC_BASELINE_VERIFIED')
        self.assertEqual(r['previous_recovery_fixture_integrity'],'VERIFIED_ACKED')
        self.assertEqual(r['monitor_fixture_d1_delivery'],'ACKED_SYNTHETIC')
        self.assertTrue(r['previous_recovery_neon_independently_queried'])
        self.assertFalse(r['monitor_neon_independently_queried'])
        self.assertEqual(r['monitor_d1_claim_attempts'],3)
        self.assertEqual(r['attention'],'NONE')
        self.assertEqual(r['production_readiness'],'BLOCKED')
        self.assertFalse(r['private_live_beta_authorized'])
        self.assertTrue(r['recovery_integrity_fixture_distinct_from_monitor_fixture'])
        self.assertFalse(r['garmin_push_enabled'])
        self.assertFalse(r['automatic_retry_enabled'])
        self.assertFalse(r['ai_data_sharing_enabled'])
        self.assertEqual(len(r['live_blocking_reasons']),4)
        for field in ('subject','event_id','recipient_key','payload','token','DATABASE_URL',
                      'summary', 'history'):
            self.assertNotIn('"'+field+'"',json.dumps(r))

    def test_unauthenticated_never_contacts_services(self):
        m=Mock(side_effect=AssertionError('monitor unexpectedly called'))
        i=Mock(side_effect=AssertionError('neon unexpectedly called'))
        r=operational_for_principal(None,env=self.env,monitor=m,integrity=i)
        self.assertEqual(r['status'],'AUTH_REQUIRED')
        self.assertEqual(r['previous_recovery_fixture_integrity'],'NOT_CHECKED')
        self.assertEqual(m.call_count,0)
        self.assertEqual(i.call_count,0)

    def test_all_mutating_operator_flags_fail_closed(self):
        for flag in MUTATION_FLAGS:
            with self.subTest(flag=flag):
                self.env[flag]='1'
                m=Mock(side_effect=AssertionError('must not call monitor'))
                i=Mock(side_effect=AssertionError('must not call neon'))
                r=self.call(monitor=m,integrity=i)
                self.assertEqual(r['status'],'OPERATOR_CONFIG_REVIEW_REQUIRED')
                self.assertEqual(r['attention'],'RESTORE_TEST_FLAGS_TO_ZERO')
                self.assertFalse(r['operator_synthetic_test_flags_disabled'])
                self.assertEqual(m.call_count,0)
                self.assertEqual(i.call_count,0)
                self.env[flag]='0'

    def test_noncanonical_values_are_not_accidentally_green(self):
        self.env[MUTATION_FLAGS[0]]='false'
        r=self.call()
        self.assertEqual(r['operational_state'],'REVIEW_REQUIRED')
        self.env[MUTATION_FLAGS[0]]='0'
        self.env[LEGACY_LIVE_FLAG]='1'
        r=self.call()
        self.assertEqual(r['operational_state'],'REVIEW_REQUIRED')
        self.assertFalse(r['legacy_live_push_request_absent'])
        self.assertFalse(r['garmin_push_enabled'])
        self.env[LEGACY_LIVE_FLAG]='false'
        self.assertTrue(self.call()['operator_configuration_review_required'])

    def test_missing_env_flags_are_inactive(self):
        r=operational_for_principal(self.user,env={},monitor=monitor_good,integrity=integrity_good)
        self.assertEqual(r['operational_state'],'SYNTHETIC_BASELINE_VERIFIED')

    def test_inconsistent_integrity_is_not_overridden_by_d1_monitor(self):
        for state in ('ACKED_NEON_MISSING','ACKED_NEON_MISMATCH','NEON_WITHOUT_D1'):
            with self.subTest(state=state):
                r=self.call(integrity=lambda *_args, **_kw:{'status':state,'neon_independently_queried':True})
                self.assertEqual(r['operational_state'],'REVIEW_REQUIRED')
                self.assertEqual(r['previous_recovery_fixture_integrity'],'INCONSISTENT')
                self.assertEqual(r['attention'],'OPERATOR_REVIEW_REQUIRED')

    def test_cannot_forge_independent_neon_evidence(self):
        for changes in ({'neon_independently_queried':False},
                        {'receipt_consistent':False},
                        {'neon_receipt_state':'MISSING'},
                        {'d1_delivery_state':'PENDING_SYNTHETIC'},
                        {'status':'VERIFIED_ACKED ', 'neon_independently_queried':True}):
            with self.subTest(changes=changes):
                payload={**integrity_good(),**changes}
                r=self.call(integrity=lambda *_args, **_kw:payload)
                self.assertNotEqual(r['operational_state'],'SYNTHETIC_BASELINE_VERIFIED')
                self.assertFalse(r['previous_recovery_neon_independently_queried'])

    def test_pending_or_missing_monitor_never_green(self):
        pending={**monitor_good(),'delivery_state':'PENDING_SYNTHETIC',
                 'd1_acknowledged':False, 'attention':'PENDING_SYNTHETIC'}
        r=self.call(monitor=lambda *_a,**_k:pending)
        self.assertEqual(r['operational_state'],'REVIEW_REQUIRED')
        self.assertEqual(r['monitor_fixture_d1_delivery'],'PENDING_SYNTHETIC')
        self.assertEqual(self.call(monitor=lambda *_a,**_k:{'status':'NOT_STARTED'})['operational_state'],
                         'REVIEW_REQUIRED')
        for value in ({**monitor_good(),'d1_claim_attempts':True},
                      {**monitor_good(),'remaining_attempts':4},
                      {**monitor_good(),'d1_acknowledged':False},
                      {**monitor_good(),'attention':'SIMULATED_D1_ACK_UNAVAILABLE'},
                      {**monitor_good(),'status':'UNKNOWN'},
                      'SUPER_SECRET'):
            with self.subTest(value=value):
                r=self.call(monitor=lambda *_a,**_k:value)
                self.assertEqual(r['operational_state'],'INDETERMINATE')
                self.assertEqual(r['monitor_fixture_d1_delivery'],'CHECK_UNAVAILABLE')

    def test_aged_pending_and_limit_flag_attention(self):
        for attention,attempts in [('PENDING_AGED_REVIEW',2),('ATTEMPT_LIMIT_REACHED',4)]:
            data={**monitor_good(),'delivery_state':'PENDING_SYNTHETIC',
                  'd1_acknowledged':False,'attention':attention,
                  'age_bucket':'OVER_24H','d1_claim_attempts':attempts,
                  'remaining_attempts':4-attempts}
            r=self.call(monitor=lambda *_a,**_k:data)
            self.assertEqual(r['operational_state'],'REVIEW_REQUIRED')
            self.assertEqual(r['attention'],'OPERATOR_REVIEW_REQUIRED')
            self.assertEqual(r['monitor_age_bucket'],'OVER_24H')

    def test_errors_sanitized_no_secrets(self):
        def nope(*args,**kwargs):
            raise RuntimeError('DATABASE_URL=TOP_SECRET; https://garmin.example/?token=oops')
        for monitor,integrity in ((nope,integrity_good),(monitor_good,nope),(nope,nope)):
            result=self.call(monitor=monitor, integrity=integrity)
            raw=json.dumps(result)
            self.assertNotIn('TOP_SECRET',raw)
            self.assertNotIn('garmin.example',raw)
            self.assertEqual(result['operational_state'],'INDETERMINATE')

    def test_integration_helpers_bound_to_current_principal(self):
        calls=[]
        def i(p, *, env):
            calls.append(('i',p,env))
            return integrity_good()
        def m(p, *, env):
            calls.append(('m',p,env))
            return monitor_good()
        self.call(integrity=i,monitor=m)
        self.assertEqual([(a,b) for a,b,_ in calls],[('i',self.user),('m',self.user)])
        self.assertTrue(all(env is self.env for _,_,env in calls))

    def test_public_diagnostic_has_no_private_data_or_probes(self):
        public=public_operational_report({**self.env, 'DATABASE_URL':'SECRET_URL',
                    'GARMINAI_EDGE_BRIDGE_TOKEN':'SECRET_TOKEN'})
        self.assertEqual(public['version'],'1.1.12')
        self.assertTrue(public['operator_synthetic_test_flags_disabled'])
        self.assertEqual(public['production_readiness'],'BLOCKED')
        self.assertTrue(public['private_subject_checks_via_authenticated_mcp_only'])
        for secret in ('SECRET_URL','SECRET_TOKEN'):
            self.assertNotIn(secret,json.dumps(public))
        app=Starlette(routes=[Route('/garmin/ingress/operational-readiness',public_operational_readiness),
                            Route('/garmin/push/activities',garmin_push_disabled,methods=['POST'])])
        with TestClient(app) as cli:
            response=cli.get('/garmin/ingress/operational-readiness')
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.headers['cache-control'],'no-store')
            self.assertNotIn('monitor_fixture_d1_delivery',response.json())
            self.assertNotIn('previous_recovery_fixture_integrity',response.json())
            self.assertEqual(cli.post('/garmin/push/activities',content=b'{}').status_code,503)

    def test_mcp_wired_and_live_routers_still_disabled(self):
        root=Path(__file__).resolve().parents[1]
        mcp=(root/'garminai_public/mcp_oauth_demo.py').read_text()
        srv=(root/'garminai_public/http_server.py').read_text()
        self.assertIn('def get_synthetic_operational_readiness(ctx: Context)',mcp)
        self.assertIn('Route("/garmin/ingress/operational-readiness", public_operational_readiness)',srv)
        self.assertIn('"version":"1.1.13"',srv)
        self.assertIn('Route("/garmin/push/activities", garmin_push_disabled',srv)
        self.assertIn('def operational_from_context(ctx)',
                      (root/'garminai_public/garmin_operational_readiness_v1112.py').read_text())


if __name__=='__main__':
    unittest.main()
