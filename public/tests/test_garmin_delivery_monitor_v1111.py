"""v1.1.11 private synthetic monitor; no real DB/network/activities in tests."""
import unittest
import json
import httpx
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient
from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_push_inbox_v111 import OfflinePostgresPushInbox
from garminai_public.garmin_delivery_monitor_v1111 import (
    MAX, MODE, CONFIRM, OPERATOR_FLAG, PREFIX, SCENARIOS, MonitorError,
    MonitorEdgeClient, recipient_for_monitor, monitor_digest, monitor_for_principal,
    scenario_for_principal,
)
from garminai_public.garmin_delivery_monitor_status_v1111 import monitor_config_status,public_monitor_status
from garminai_public.garmin_http_staging import garmin_push_disabled
from test_garmin_push_inbox_v111 import FakePg, DB

TOKEN = 'V1111_FAKE_BRIDGE_TOKEN_LONG_ENOUGH_FOR_TESTS_1234567'
URL = 'https://garminai-synthetic-edge-v116.zbedic.workers.dev'


class FakeMonitorEdge:
    def __init__(self, db):
        self.db = db
        self.rows = {}
        self.calls = []
        self.fail = None
        self.invalid = False

    def exchange(self, action, tenant, event, failure_code=None):
        self.calls.append((action, tenant, event))
        if self.fail == action:
            raise MonitorError('TEST_ONLY_FAILURE')
        key = tenant, event
        if action == 'seed':
            self.rows.setdefault(key, {'attempts': 0, 'ack': False, 'failure': 'NONE',
                                       'history': [{'attempt':0,'action':'SEED','code':'NONE'}],
                                       'age': 'UNDER_30M'})
        row = self.rows.get(key)
        if row is None:
            if action == 'inspect':
                return None
            raise MonitorError('MISSING')
        before_attempts=row['attempts']
        if action == 'claim' and not row['ack'] and row['attempts'] < MAX:
            row['attempts'] += 1
            row['history'].insert(0, {'attempt':row['attempts'],'action':'CLAIM','code':'NONE'})
        if action == 'fail' and not row['ack'] and row['attempts']:
            if not any(h['action']=='FAIL' and h['attempt']==row['attempts'] for h in row['history']):
                row['failure']=failure_code
                row['history'].insert(0,{'attempt':row['attempts'],'action':'FAIL','code':failure_code})
        if action == 'ack' and row['attempts'] and not row['ack']:
            assert any(aid == event for _,aid in self.db.inbox), 'ACK BEFORE NEON COMMIT'
            row['ack']=True
            row['history'].insert(0, {'attempt':row['attempts'],'action':'ACK','code':'NONE'})
        status = ('ACKED_SYNTHETIC' if row['ack'] else
                  'ATTEMPT_LIMIT_REACHED' if row['attempts']==MAX else
                  'CLAIM_REQUIRED' if action=='ack' and row['attempts']==0 else
                  'PENDING_SYNTHETIC')
        return {'status':status,'mode':MODE,'event_id':event,
                **({'claim_accepted':action=='claim' and row['attempts']>before_attempts} if action=='claim' else {}),
                'payload_digest':monitor_digest(tenant,event),
                'acknowledged':row['ack'],'attempts':row['attempts'],
                'remaining_attempts':MAX-row['attempts'],
                'last_failure_code':row['failure'], 'age_bucket':row['age'],
                'history':row['history'][:6]}


class MonitorTests(unittest.TestCase):
    def setUp(self):
        verifier=DemoIdentityVerifier(b'test-signer-test-signer-test-signer-1')
        self.a=verifier.verify(verifier.issue_for_test('alice'))
        self.b=verifier.verify(verifier.issue_for_test('bob'))
        self.db=FakePg()
        self.store=OfflinePostgresPushInbox(DB,connection_factory=self.db.connect)
        self.edge=FakeMonitorEdge(self.db)
        self.env={'GARMINAI_EDGE_BRIDGE_URL':URL,'GARMINAI_EDGE_BRIDGE_TOKEN':TOKEN,
                  OPERATOR_FLAG:'0', 'GARMINAI_EDGE_RECOVERY_STAGING_ENABLED':'0'}

    def view(self, who=None):
        return monitor_for_principal(who or self.a,env=self.env,edge=self.edge)

    def go(self, action, who=None, confirmation=CONFIRM):
        return scenario_for_principal(who or self.a, confirmation, action,
            env=self.env,edge=self.edge,store=self.store,
            lookup=lambda p:self.db.link.get(p.subject))

    def enable(self):
        self.env[OPERATOR_FLAG]='1'

    def test_opt_in_and_confirmation_prevent_side_effects(self):
        self.assertEqual(self.view()['status'],'NOT_STARTED')
        self.assertEqual(self.go('SEED_PENDING')['status'],'OPERATOR_DISABLED')
        self.enable()
        self.assertEqual(self.go('SEED_PENDING',confirmation='WRONG')['status'],'CONFIRMATION_REQUIRED')
        self.assertEqual(self.go('ACTIVATE_GARMIN')['status'],'INVALID_SCENARIO')
        self.assertEqual(self.go('RECOVER')['status'],'NOT_STARTED')
        self.assertFalse(self.edge.rows)
        self.assertFalse(self.db.inbox)

    def test_full_scenario_chain_and_bounded_monitor(self):
        self.enable()
        self.assertEqual(self.go('SEED_PENDING')['status'],'PENDING_SYNTHETIC')
        self.assertEqual(self.view()['d1_claim_attempts'],0)
        self.assertEqual(self.go('SIMULATE_NEON_UNAVAILABLE')['status'],
                         'SIMULATED_NEON_UNAVAILABLE_D1_PENDING')
        self.assertEqual(len(self.db.inbox),0)
        pending=self.view()
        self.assertEqual(pending['last_failure_code'],'SIMULATED_NEON_UNAVAILABLE')
        self.assertEqual(pending['d1_claim_attempts'],1)
        self.assertEqual(self.go('SIMULATE_ACK_UNAVAILABLE')['status'],
                         'SIMULATED_ACK_UNAVAILABLE_NEON_COMMITTED')
        self.assertEqual(len(self.db.inbox),1)
        self.assertEqual(self.view()['d1_claim_attempts'],2)
        self.assertFalse(self.view()['d1_acknowledged'])
        final=self.go('RECOVER')
        self.assertEqual(final['status'],'PASS')
        self.assertTrue(final['neon_duplicate_prevented'])
        self.assertEqual(final['d1_claim_attempts'],3)
        self.assertEqual(len(self.db.inbox),1)
        audit=self.view()
        self.assertEqual(audit['delivery_state'],'ACKED_SYNTHETIC')
        self.assertEqual(audit['attention'],'NONE')
        self.assertEqual(audit['remaining_attempts'],1)
        self.assertFalse(audit['neon_independently_queried'])
        before=len(self.edge.calls)
        self.assertEqual(self.go('RECOVER')['status'],'ALREADY_ACKNOWLEDGED')
        self.assertEqual(len(self.edge.calls),before+1)
        self.assertEqual(len(self.db.inbox),1)

    def test_operator_off_readonly_monitor_without_additional_delivery(self):
        self.enable();self.go('SEED_PENDING')
        self.env[OPERATOR_FLAG]='0'
        before=dict(self.db.inbox)
        self.assertEqual(self.view()['status'],'OK')
        self.assertEqual(self.go('RECOVER')['status'],'OPERATOR_DISABLED')
        self.assertEqual(self.db.inbox,before)
        self.assertEqual(self.edge.calls[-1][0],'inspect')

    def test_claim_limit_bounded_and_aged_status(self):
        self.enable();self.go('SEED_PENDING')
        for _ in range(4):
            self.assertEqual(self.go('SIMULATE_NEON_UNAVAILABLE')['status'],
                             'SIMULATED_NEON_UNAVAILABLE_D1_PENDING')
        self.assertEqual(self.view()['remaining_attempts'],0)
        self.assertEqual(self.view()['attention'],'ATTEMPT_LIMIT_REACHED')
        self.assertEqual(self.go('RECOVER')['status'],'ATTEMPT_LIMIT_REACHED')
        self.assertFalse(self.db.inbox)
        key=recipient_for_monitor(self.a,TOKEN)
        self.edge.rows[key]['attempts']=1
        self.edge.rows[key]['age']='OVER_24H'
        self.assertEqual(self.view()['attention'],'PENDING_AGED_REVIEW')

    def test_neon_failure_preserves_d1_pending(self):
        self.enable();self.go('SEED_PENDING')
        self.db.migrated=False
        self.assertEqual(self.go('RECOVER')['status'],'NEON_WRITE_NOT_CONFIRMED')
        self.assertEqual(self.view()['delivery_state'],'PENDING_SYNTHETIC')
        self.assertFalse(self.db.inbox)
        self.db.migrated=True
        self.assertEqual(self.go('RECOVER')['status'],'PASS')
        self.assertEqual(len(self.db.inbox),1)

    def test_ack_failure_preserves_pending_and_retry_idempotency(self):
        self.enable();self.go('SEED_PENDING')
        self.edge.fail='ack'
        self.assertEqual(self.go('RECOVER')['status'],'EDGE_MONITOR_NOT_READY')
        self.assertEqual(len(self.db.inbox),1)
        self.assertEqual(self.view()['delivery_state'],'PENDING_SYNTHETIC')
        self.edge.fail=None
        self.assertEqual(self.go('RECOVER')['status'],'PASS')
        self.assertEqual(len(self.db.inbox),1)

    def test_two_user_isolation_and_no_secrets_in_results(self):
        self.enable()
        self.go('SEED_PENDING',self.a)
        self.assertEqual(self.view(self.b)['status'],'NOT_STARTED')
        self.go('RECOVER',self.a)
        self.assertEqual(self.view(self.b)['status'],'NOT_STARTED')
        self.go('SEED_PENDING',self.b)
        self.go('RECOVER',self.b)
        self.assertEqual(len(self.db.inbox),2)
        for user in (self.a,self.b):
            res=json.dumps(self.view(user))
            for forbidden in (TOKEN,'alice','bob','GARMIN_A',PREFIX,'recipient_key','event_id'):
                self.assertNotIn(forbidden,res)
        self.assertNotEqual(recipient_for_monitor(self.a,TOKEN),recipient_for_monitor(self.b,TOKEN))

    def test_config_auth_and_link_fail_closed(self):
        self.enable()
        self.assertEqual(monitor_for_principal(None,env=self.env)['status'],'NEON_AUTH_REQUIRED')
        self.assertEqual(scenario_for_principal(None,CONFIRM,'RECOVER',env=self.env)['status'],'NEON_AUTH_REQUIRED')
        self.db.link.pop('alice')
        self.assertEqual(self.go('SEED_PENDING')['status'],'GARMIN_LINK_REQUIRED')
        bad=dict(self.env,GARMINAI_EDGE_BRIDGE_URL='http://127.0.0.1')
        self.assertEqual(monitor_for_principal(self.a,env=bad)['status'],'MONITOR_CONFIG_NOT_READY')
        self.assertEqual(scenario_for_principal(self.a,CONFIRM,'SEED_PENDING',env=bad)['status'],'MONITOR_CONFIG_NOT_READY')

    def test_public_diagnostic_private_details_not_exposed(self):
        cfg=monitor_config_status({OPERATOR_FLAG:'1','GARMINAI_EDGE_BRIDGE_TOKEN':'TOP_SECRET'})
        self.assertEqual(cfg['version'],'1.1.11')
        self.assertTrue(cfg['operator_synthetic_test_enabled'])
        self.assertFalse(cfg['automatic_retry_enabled'])
        self.assertEqual(cfg['production_readiness'],'BLOCKED')
        self.assertNotIn('TOP_SECRET',str(cfg))
        app=Starlette(routes=[Route('/garmin/ingress/delivery-monitor',public_monitor_status),
                              Route('/garmin/push/activities',garmin_push_disabled,methods=['POST'])])
        with TestClient(app) as client:
            self.assertEqual(client.get('/garmin/ingress/delivery-monitor').json()['version'],'1.1.11')
            self.assertEqual(client.post('/garmin/push/activities',data=b'{}').status_code,503)


class MonitorHttpClientTests(unittest.TestCase):
    def test_validation_and_bounded_responses(self):
        verifier=DemoIdentityVerifier(b'test-signer-test-signer-test-signer-1')
        subject=verifier.verify(verifier.issue_for_test('alice'))
        tenant,event=recipient_for_monitor(subject,TOKEN)
        good={'mode':MODE,'status':'PENDING_SYNTHETIC','event_id':event,
              'payload_digest':monitor_digest(tenant,event),'acknowledged':False,
              'attempts':0,'remaining_attempts':4,'last_failure_code':'NONE',
              'age_bucket':'UNDER_30M','history':[{'attempt':0,'action':'SEED','code':'NONE'}]}
        def mk(payload=good,status=200,ctype='application/json'):
            def handler(req):
                self.assertEqual(req.url.host,'garminai-synthetic-edge-v116.zbedic.workers.dev')
                self.assertEqual(req.headers.get('x-bridge-token'),TOKEN)
                return httpx.Response(status,json=payload,headers={'content-type':ctype})
            return MonitorEdgeClient(URL,TOKEN,client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler)))
        self.assertEqual(mk().exchange('inspect',tenant,event)['attempts'],0)
        with self.assertRaises(MonitorError):
            mk(good).exchange('claim',tenant,event)
        self.assertIsNone(mk({'mode':MODE,'status':'SYNTHETIC_EVENT_NOT_FOUND'},404).exchange('inspect',tenant,event))
        for value in ({**good,'attempts':True},{**good,'remaining_attempts':0},
                      {**good,'history':[{'attempt':0,'action':'FAIL','code':'NONE'}]},
                      {**good,'event_id':'OTHER'}, {**good,'acknowledged':True}):
            with self.assertRaises(MonitorError):
                mk(value).exchange('inspect',tenant,event)
        for payload,status in [(good,503),({'mode':MODE,'status':'NOT_FOUND'},404)]:
            with self.assertRaises(MonitorError):
                mk(payload,status).exchange('inspect',tenant,event)
        with self.assertRaises(MonitorError):
            mk().exchange('delete',tenant,event)
        with self.assertRaises(MonitorError):
            mk().exchange('fail',tenant,event,'REAL_ERROR_WITH_SENSITIVE_DATA')

if __name__=='__main__':
    unittest.main()
