"""v1.1.10: independently READ ONLY reconcile ONE fictional v1.1.8 receipt.

Private authenticated MCP only. This module NEVER queries genuine Garmin activity
records, does not mutate D1/Neon, does not enable Garmin push and does not show
IDs, stored JSON, hashes, credentials, timestamps or subjects to the caller.
It checks the exact deterministic synthetic fixture, not an arbitrary ID.
"""
from __future__ import annotations

import hmac
import json
import os
import re

from .garmin_activity_staging import StagedActivity
from .garmin_delivery_observability_v119 import observe_for_principal
from .garmin_delivery_recovery_v118 import FIXTURE_START, recipient_for_recovery
from .garmin_edge_to_neon_v117 import _bridge_config
from .garmin_push_inbox_v111 import _summary_hash
from .garmin_push_rehearsal_v110 import _serialized, normalized_summary
from .identity import VerifiedPrincipal
from .postgres_store import validate_database_url

MODE = 'SYNTHETIC_RECEIPT_INTEGRITY_READ_ONLY'
VERSION = '1.1.10'
REQUIRED_TABLES = frozenset(('athletes', 'garmin_credentials', 'garmin_push_inbox'))


def _expected_summary(linked_garmin_user_id: str, event_id: str) -> str:
    # Match the fixed fictional v1.1.8 writer, using exactly the same bounded
    # allowlisted normalization but WITHOUT reading anything from Garmin API.
    fixture = StagedActivity(linked_garmin_user_id, event_id, 'RUNNING',
                             FIXTURE_START, 1200.0, 4000.0)
    return _serialized(normalized_summary(fixture))


class NeonSyntheticReceiptReader:
    """Fixed synthetic row, verified subject, least-privileged, read-only txn.

    `connection_factory` is test injection only; production always psycopg.
    """

    def __init__(self, database_url=None, *, connection_factory=None):
        self.database_url = validate_database_url(database_url or os.environ.get('DATABASE_URL', ''))
        self.connection_factory = connection_factory

    def inspect(self, principal: VerifiedPrincipal, event_id: str) -> dict:
        if not isinstance(principal, VerifiedPrincipal):
            return {'state': 'AUTH_REQUIRED', 'independently_queried': False}
        if (not isinstance(event_id, str) or
                not re.fullmatch(r'SYNTHETIC_RECOVERY_V118_[0-9a-f]{32}', event_id)):
            return {'state': 'AUDIT_UNAVAILABLE', 'independently_queried': False}
        if self.connection_factory is None:
            import psycopg
            factory = lambda url: psycopg.connect(url, connect_timeout=8, autocommit=False)
        else:
            factory = self.connection_factory
        # Never read from a connection running as schema owner or superuser.
        # SET TRANSACTION READ ONLY must precede the first SELECT.
        with factory(self.database_url) as conn:
            with conn.cursor() as cur:
                cur.execute('SET TRANSACTION READ ONLY')
                cur.execute('SELECT current_user')
                role = cur.fetchone()
                if not role or role[0] != 'garminai_app':
                    return {'state': 'AUDIT_UNAVAILABLE', 'independently_queried': False}
                cur.execute("SELECT set_config('garminai.subject', %s, true)",
                            (principal.subject,))
                cur.execute('''SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                    FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                    WHERE n.nspname='garminai' AND c.relname IN
                    ('athletes','garmin_credentials','garmin_push_inbox')''')
                flags = {name: (rls, force) for name, rls, force in cur.fetchall()}
                if set(flags) != REQUIRED_TABLES or not all(
                        rls and force for rls, force in flags.values()):
                    return {'state': 'AUDIT_UNAVAILABLE', 'independently_queried': False}
                # A linked identity is required even for read-only audit.
                cur.execute('''SELECT a.garmin_user_id FROM garminai.athletes a
                    JOIN garminai.garmin_credentials c ON c.subject=a.subject
                    WHERE a.subject=%s''', (principal.subject,))
                owner = cur.fetchone()
                if (not owner or not isinstance(owner[0], str) or
                        not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}', owner[0])):
                    return {'state': 'LINK_NOT_VERIFIED', 'independently_queried': False}
                expected_json = _expected_summary(owner[0], event_id)
                expected_hash = _summary_hash(principal.subject, event_id, expected_json)
                # Strictly one known fictional row. No table scans, no full
                # activity listings or arbitrary caller-supplied identifiers.
                cur.execute('''SELECT payload_sha256, summary
                    FROM garminai.garmin_push_inbox
                    WHERE subject=%s AND activity_id=%s''',
                    (principal.subject, event_id))
                found = cur.fetchone()
                if found is None:
                    return {'state': 'MISSING', 'independently_queried': True}
                if len(found) != 2 or not isinstance(found[0], str) or not isinstance(
                        found[1], (str, dict)):
                    return {'state': 'MISMATCH', 'independently_queried': True}
                try:
                    parsed = json.loads(found[1]) if isinstance(found[1], str) else found[1]
                    same_summary = hmac.compare_digest(
                        _serialized(parsed).encode('utf-8'), expected_json.encode('utf-8'))
                    same_hash = hmac.compare_digest(found[0], expected_hash)
                except (ValueError, TypeError, UnicodeError):
                    return {'state': 'MISMATCH', 'independently_queried': True}
                return {'state': 'MATCHED' if same_hash and same_summary else 'MISMATCH',
                        'independently_queried': True}


def _classify(d1_state: str, neon_state: str):
    """Report integrity separately from delivery progress; never repair rows."""
    if d1_state == 'ACKED_SYNTHETIC' and neon_state == 'MATCHED':
        return 'VERIFIED_ACKED', 'NONE'
    if d1_state == 'ACKED_SYNTHETIC' and neon_state == 'MISSING':
        return 'ACKED_NEON_MISSING', 'OPERATOR_REVIEW_REQUIRED'
    if d1_state == 'ACKED_SYNTHETIC' and neon_state == 'MISMATCH':
        return 'ACKED_NEON_MISMATCH', 'OPERATOR_REVIEW_REQUIRED'
    if d1_state == 'PENDING_SYNTHETIC' and neon_state == 'MATCHED':
        return 'NEON_COMMITTED_ACK_PENDING', 'PENDING_ACK_REVIEW'
    if d1_state == 'PENDING_SYNTHETIC' and neon_state == 'MISSING':
        return 'PENDING_WITHOUT_NEON', 'DELIVERY_PENDING'
    if d1_state == 'PENDING_SYNTHETIC' and neon_state == 'MISMATCH':
        return 'PENDING_NEON_MISMATCH', 'OPERATOR_REVIEW_REQUIRED'
    if d1_state == 'NOT_STARTED' and neon_state == 'MISSING':
        return 'NOT_STARTED', 'NONE'
    if d1_state == 'NOT_STARTED' and neon_state in ('MATCHED', 'MISMATCH'):
        return 'NEON_WITHOUT_D1', 'OPERATOR_REVIEW_REQUIRED'
    return 'INDETERMINATE', 'CHECK_UNAVAILABLE'


def integrity_for_principal(principal, *, env=None, edge=None, reader=None):
    """Read D1 state and *independently* query Neon, no writes or user data."""
    base = {
        'version': VERSION, 'mode': MODE,
        'read_only': True, 'real_garmin_activities_used': False,
        'garmin_push_enabled': False, 'ai_data_sharing_enabled': False,
        'production_readiness': 'BLOCKED', 'automatic_retry_enabled': False,
        'last_error_details_recorded': False, 'delivery_age_available': False,
    }
    if not isinstance(principal, VerifiedPrincipal):
        return {**base, 'status': 'NEON_AUTH_REQUIRED',
                'neon_independently_queried': False}
    e = os.environ if env is None else env
    cfg = _bridge_config(e)
    if cfg is None:
        return {**base, 'status': 'AUDIT_CONFIG_NOT_READY',
                'neon_independently_queried': False}
    try:
        _, event_id = recipient_for_recovery(principal, cfg[1])
        d1 = observe_for_principal(principal, env=e, edge=edge)
        d1_state = (d1.get('delivery_state')
                    if d1.get('status') == 'OK' else
                    'NOT_STARTED' if d1.get('status') == 'NOT_STARTED'
                    else 'UNAVAILABLE')
        # Do not trust D1 as proof of Neon durability. Establish a separate,
        # least-privileged connection and verify digest + normalized JSON.
        try:
            neon = (reader or NeonSyntheticReceiptReader(
                database_url=e.get('DATABASE_URL'))).inspect(principal, event_id)
            if not isinstance(neon, dict) or neon.get('state') not in (
                    'MATCHED', 'MISSING', 'MISMATCH', 'LINK_NOT_VERIFIED',
                    'AUDIT_UNAVAILABLE') or type(neon.get('independently_queried')) is not bool:
                raise ValueError('Unexpected reader response')
            if neon['state'] in ('MATCHED', 'MISSING', 'MISMATCH') and not neon['independently_queried']:
                # Never claim independent Neon verification without actually
                # executing the scoped read-only inbox SELECT.
                raise ValueError('Neon row was not independently checked')
        except Exception:
            neon = {'state': 'AUDIT_UNAVAILABLE', 'independently_queried': False}
        neon_state = neon['state']
        status, attention = _classify(d1_state, neon_state)
        result = {
            **base, 'status': status, 'attention': attention,
            'd1_delivery_state': d1_state, 'neon_receipt_state': neon_state,
            'neon_independently_queried': neon['independently_queried'],
            'receipt_consistent': status == 'VERIFIED_ACKED',
            'subject_scoped': True,
        }
        if d1_state in ('ACKED_SYNTHETIC', 'PENDING_SYNTHETIC'):
            attempts = d1.get('d1_claim_attempts')
            if type(attempts) is int and 0 <= attempts <= 1000000:
                result['d1_claim_attempts'] = attempts
        return result
    except Exception:
        return {**base, 'status': 'INDETERMINATE', 'attention': 'CHECK_UNAVAILABLE',
                'neon_independently_queried': False, 'receipt_consistent': False}


def integrity_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return integrity_for_principal(_principal_from_context(ctx))
