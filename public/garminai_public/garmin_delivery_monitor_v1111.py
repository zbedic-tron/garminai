"""v1.1.11: private synthetic-only D1 backlog monitor and failure-code journal.

One NEW, fixed fictional event per verified user. No scheduled delivery, no
public write endpoint, no Garmin push/API, no real Garmin activity to ChatGPT.
Every mutation requires explicit operator opt-in and a literal confirmation.
The Worker enforces FOUR claims in one conditional atomic D1 UPDATE, including
when several callers race. This is NOT a production queue or SLA monitor.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re

from .garmin_delivery_recovery_v118 import _synthetic_neon_write
from .garmin_edge_to_neon_v117 import _bridge_config, _linked_user_id, recipient_for
from .garmin_push_rehearsal_v110 import (PushConflictingReplay, PushOwnershipRejected,
                                        PushStorageUnavailable)
from .identity import VerifiedPrincipal

VERSION = '1.1.11'
MODE = 'SYNTHETIC_MONITOR_ONLY'
KIND = 'SYNTHETIC_MONITOR'
PREFIX = 'SYNTHETIC_MONITOR_V1111_'
CONFIRM = 'RUN_SYNTHETIC_MONITOR_V1111'
OPERATOR_FLAG = 'GARMINAI_EDGE_MONITOR_STAGING_ENABLED'
SCENARIOS = frozenset(('SEED_PENDING', 'SIMULATE_NEON_UNAVAILABLE',
                       'SIMULATE_ACK_UNAVAILABLE', 'RECOVER'))
FAIL_CODES = frozenset(('NONE', 'SIMULATED_NEON_UNAVAILABLE',
                        'SIMULATED_D1_ACK_UNAVAILABLE'))
STATE_CODES = frozenset(('PENDING_SYNTHETIC', 'ACKED_SYNTHETIC',
                         'ATTEMPT_LIMIT_REACHED', 'CLAIM_REQUIRED'))
MAX = 4


class MonitorError(Exception):
    """Sanitized internal error (no URL, payload or token exposure)."""


def recipient_for_monitor(principal: VerifiedPrincipal, token: str) -> tuple[str, str]:
    tenant, _ = recipient_for(principal, token)
    event = hmac.new(token.encode('utf-8'),
                     b'garminai-v1111-monitor-event\x00' + tenant.encode('ascii'),
                     hashlib.sha256).hexdigest()[:32]
    return tenant, PREFIX + event


def monitor_digest(tenant: str, event: str) -> str:
    return hashlib.sha256((tenant+'\x00'+event+'\x00'+KIND).encode('ascii')).hexdigest()


class MonitorEdgeClient:
    """Pinned HTTPS, JSON-only, no redirects, no proxies; strict response schema."""
    def __init__(self, url, token, *, client_factory=None):
        self.url, self.token, self.client_factory = url, token, client_factory

    def exchange(self, action: str, tenant: str, event: str, failure_code=None):
        if action not in ('inspect', 'seed', 'claim', 'fail', 'ack'):
            raise MonitorError('INVALID_ACTION')
        if action == 'fail' and failure_code not in FAIL_CODES - {'NONE'}:
            raise MonitorError('INVALID_FAILURE_CODE')
        if action != 'fail' and failure_code is not None:
            raise MonitorError('UNEXPECTED_FAILURE_CODE')
        import httpx
        factory = self.client_factory or (lambda: httpx.Client(
            timeout=httpx.Timeout(9.0), follow_redirects=False, trust_env=False))
        body = {'kind': KIND, 'recipient_key': tenant, 'event_id': event}
        if failure_code is not None:
            body['failure_code'] = failure_code
        try:
            with factory() as client:
                response = client.post(self.url + '/_lab/monitor/' + action,
                    json=body, headers={'x-bridge-token': self.token,
                                        'accept': 'application/json'})
            content_type = response.headers.get('content-type', '').split(';', 1)[0].lower()
            if content_type != 'application/json' or len(response.content) > 4096:
                raise MonitorError('EDGE_INVALID_RESPONSE')
            parsed = response.json()
            if (not isinstance(parsed, dict) or parsed.get('mode') != MODE):
                raise MonitorError('EDGE_INVALID_RESPONSE')
            if response.status_code == 404 and action == 'inspect' and \
                    parsed.get('status') == 'SYNTHETIC_EVENT_NOT_FOUND':
                return None
            if response.status_code != 200:
                raise MonitorError('EDGE_NOT_READY')
            if (parsed.get('event_id') != event or
                    not isinstance(parsed.get('payload_digest'), str) or
                    not re.fullmatch(r'[0-9a-f]{64}', parsed['payload_digest']) or
                    parsed['payload_digest'] != monitor_digest(tenant, event) or
                    parsed.get('status') not in STATE_CODES or
                    type(parsed.get('acknowledged')) is not bool or
                    type(parsed.get('attempts')) is not int or
                    type(parsed.get('remaining_attempts')) is not int or
                    not 0 <= parsed['attempts'] <= MAX or
                    parsed['remaining_attempts'] != MAX - parsed['attempts'] or
                    parsed.get('last_failure_code') not in FAIL_CODES or
                    parsed.get('age_bucket') not in ('UNDER_30M', '30M_TO_24H', 'OVER_24H') or
                    type(parsed.get('history')) is not list or len(parsed['history']) > 6 or
                    parsed['acknowledged'] != (parsed['status'] == 'ACKED_SYNTHETIC')):
                raise MonitorError('EDGE_INVALID_RECEIPT')
            if action == 'claim' and type(parsed.get('claim_accepted')) is not bool:
                raise MonitorError('EDGE_CLAIM_NOT_VERIFIED')
            if action != 'claim' and 'claim_accepted' in parsed:
                raise MonitorError('UNEXPECTED_CLAIM_METADATA')
            if parsed['status'] == 'ATTEMPT_LIMIT_REACHED' and parsed['remaining_attempts'] != 0:
                raise MonitorError('EDGE_INVALID_RECEIPT')
            if parsed['status'] == 'CLAIM_REQUIRED' and parsed['attempts'] != 0:
                raise MonitorError('EDGE_INVALID_RECEIPT')
            history = parsed['history']
            if not all(isinstance(h, dict) and set(h) == {'attempt','action','code'} and
                       type(h['attempt']) is int and 0 <= h['attempt'] <= MAX and
                       h['action'] in ('SEED','CLAIM','FAIL','ACK') and
                       h['code'] in FAIL_CODES and
                       (h['action'] == 'FAIL') == (h['code'] != 'NONE')
                       for h in history):
                raise MonitorError('EDGE_INVALID_JOURNAL')
            # Only coarse, allowlisted metadata ever reaches authenticated MCP.
            return parsed
        except MonitorError:
            raise
        except Exception as exc:
            raise MonitorError('EDGE_UNREACHABLE') from exc


def _base():
    return {'version': VERSION, 'mode': MODE, 'synthetic_only': True,
            'automatic_retry_enabled': False, 'real_garmin_activities_used': False,
            'garmin_push_enabled': False, 'ai_data_sharing_enabled': False,
            'production_readiness': 'BLOCKED', 'neon_independently_queried': False,
            'last_real_error_details_recorded': False, 'subject_scoped': True}


def _view(receipt):
    if receipt is None:
        return {**_base(), 'status': 'NOT_STARTED', 'delivery_state': 'NOT_STARTED',
                'attention': 'NONE', 'd1_claim_attempts': 0,
                'remaining_attempts': MAX, 'history': [], 'read_only': True}
    if receipt['acknowledged']:
        attention = 'NONE'
    elif receipt['remaining_attempts'] == 0:
        attention = 'ATTEMPT_LIMIT_REACHED'
    elif receipt['age_bucket'] in ('30M_TO_24H', 'OVER_24H'):
        attention = 'PENDING_AGED_REVIEW'
    else:
        attention = 'PENDING_SYNTHETIC'
    return {**_base(), 'status': 'OK',
            'delivery_state': 'ACKED_SYNTHETIC' if receipt['acknowledged'] else 'PENDING_SYNTHETIC',
            'd1_acknowledged': receipt['acknowledged'],
            'd1_claim_attempts': receipt['attempts'],
            'remaining_attempts': receipt['remaining_attempts'],
            'last_failure_code': receipt['last_failure_code'],
            'age_bucket': receipt['age_bucket'],
            'history': receipt['history'],
            'attention': attention, 'read_only': True}


def monitor_for_principal(principal, *, env=None, edge=None):
    """MCP subject-scoped read-only status; NEVER query other users or scan D1."""
    if not isinstance(principal, VerifiedPrincipal):
        return {**_base(), 'status': 'NEON_AUTH_REQUIRED', 'read_only': True}
    e = os.environ if env is None else env
    cfg = _bridge_config(e)
    if cfg is None:
        return {**_base(), 'status': 'MONITOR_CONFIG_NOT_READY', 'read_only': True}
    try:
        tenant, event = recipient_for_monitor(principal, cfg[1])
        receipt = (edge or MonitorEdgeClient(*cfg)).exchange('inspect', tenant, event)
        return _view(receipt)
    except MonitorError:
        return {**_base(), 'status': 'MONITOR_UNAVAILABLE', 'read_only': True}
    except Exception:
        return {**_base(), 'status': 'MONITOR_UNAVAILABLE', 'read_only': True}


def scenario_for_principal(principal, confirmation, scenario, *, env=None, edge=None,
                           lookup=None, store=None):
    """One operator-confirmed fictional workflow; D1 enforces retry cap."""
    if not isinstance(principal, VerifiedPrincipal):
        return {'status': 'NEON_AUTH_REQUIRED'}
    if confirmation != CONFIRM:
        return {'status': 'CONFIRMATION_REQUIRED', 'required': CONFIRM}
    if scenario not in SCENARIOS:
        return {'status': 'INVALID_SCENARIO', 'allowed_scenarios': sorted(SCENARIOS)}
    e = os.environ if env is None else env
    if e.get(OPERATOR_FLAG) != '1':
        return {'status': 'OPERATOR_DISABLED'}
    cfg = _bridge_config(e)
    if cfg is None:
        return {'status': 'MONITOR_CONFIG_NOT_READY'}
    try:
        user_id = (lookup or _linked_user_id)(principal)
        if not isinstance(user_id, str) or not user_id:
            return {'status': 'GARMIN_LINK_REQUIRED'}
        tenant,event = recipient_for_monitor(principal,cfg[1])
        service = edge or MonitorEdgeClient(*cfg)
        receipt = service.exchange('inspect',tenant,event)
        if scenario != 'SEED_PENDING' and receipt is None:
            return {'status': 'NOT_STARTED', 'retry_performed': False}
        if receipt and receipt['acknowledged']:
            return {'status': 'ALREADY_ACKNOWLEDGED', 'retry_performed': False}
        if scenario == 'SEED_PENDING':
            receipt = service.exchange('seed',tenant,event)
            if receipt['acknowledged']:
                return {'status': 'ALREADY_ACKNOWLEDGED', 'retry_performed': False}
            return {'status': 'PENDING_SYNTHETIC', 'd1_acknowledged': False,
                    'd1_claim_attempts': receipt['attempts'], 'neon_write_attempted': False,
                    'real_garmin_activities_used': False}
        if receipt['remaining_attempts'] == 0:
            return {'status': 'ATTEMPT_LIMIT_REACHED', 'retry_performed': False}
        claimed = service.exchange('claim',tenant,event)
        if claimed['acknowledged']:
            return {'status': 'ALREADY_ACKNOWLEDGED', 'retry_performed': False}
        if not claimed['claim_accepted']:
            return {'status': 'ATTEMPT_LIMIT_REACHED' if claimed['remaining_attempts'] == 0
                    else 'CLAIM_NOT_CONFIRMED', 'retry_performed': False}
        if claimed['attempts'] <= receipt['attempts']:
            # Fail closed on concurrent/idempotency anomalies; never write Neon.
            return {'status': 'CLAIM_NOT_CONFIRMED', 'retry_performed': False}
        if scenario == 'SIMULATE_NEON_UNAVAILABLE':
            failed = service.exchange('fail',tenant,event,'SIMULATED_NEON_UNAVAILABLE')
            return {'status': 'SIMULATED_NEON_UNAVAILABLE_D1_PENDING',
                    'd1_acknowledged': False, 'd1_claim_attempts': failed['attempts'],
                    'retry_safe': failed['remaining_attempts'] > 0,
                    'neon_write_attempted': False,
                    'real_garmin_activities_used': False}
        # At most one fixed fictional Neon inbox row. Duplicate safe.
        _synthetic_neon_write(principal,user_id,event,store)
        if scenario == 'SIMULATE_ACK_UNAVAILABLE':
            failed = service.exchange('fail',tenant,event,'SIMULATED_D1_ACK_UNAVAILABLE')
            return {'status': 'SIMULATED_ACK_UNAVAILABLE_NEON_COMMITTED',
                    'neon_committed_or_existing': True,
                    'd1_acknowledged': False, 'd1_claim_attempts': failed['attempts'],
                    'retry_safe': failed['remaining_attempts'] > 0,
                    'real_garmin_activities_used': False}
        # Neon commit is established before D1 ACK; no ACK on failed write.
        ack = service.exchange('ack',tenant,event)
        if not ack['acknowledged']:
            return {'status': 'NEON_COMMITTED_ACK_UNCONFIRMED', 'retry_safe': True}
        return {'status': 'PASS', 'mode': MODE, 'scenario': 'RECOVER',
                'neon_committed_or_existing': True, 'neon_duplicate_prevented': True,
                'd1_acknowledged': True, 'd1_claim_attempts': ack['attempts'],
                'subject_scoped': True, 'real_garmin_activities_used': False,
                'garmin_push_enabled': False, 'ai_data_sharing_enabled': False}
    except MonitorError:
        return {'status': 'EDGE_MONITOR_NOT_READY', 'retry_safe': True}
    except (PushConflictingReplay, PushOwnershipRejected, PushStorageUnavailable,
            ValueError, PermissionError):
        return {'status': 'NEON_WRITE_NOT_CONFIRMED', 'retry_safe': True}
    except Exception:
        return {'status': 'MONITOR_CHECK_NOT_READY', 'retry_safe': True}


def monitor_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return monitor_for_principal(_principal_from_context(ctx))


def scenario_from_context(ctx, confirmation, scenario):
    from .garmin_link_v101 import _principal_from_context
    return scenario_for_principal(_principal_from_context(ctx), confirmation, scenario)
