"""v1.1.12 — configuration and subject-scoped SYNTHETIC operational checklist.

NOT a Garmin sender verifier, live webhook readiness decision, general queue
monitor, or authorization for real activity processing. All private reads use
existing authenticated MCP paths; no POSTs, test seeds, retry or DB mutation.
The v1.1.8 Neon integrity fixture and v1.1.11 D1 monitor fixture are DISTINCT.
"""
from __future__ import annotations

import os
from collections.abc import Mapping

from starlette.responses import JSONResponse

from .garmin_push_readiness_v114 import BLOCKERS
from .identity import VerifiedPrincipal

VERSION = '1.1.12'
MODE = 'SYNTHETIC_OPERATIONAL_READINESS_READ_ONLY'

# These are MUTATING test operations, not the separate OAuth/ChatGPT login flags.
# Public results are aggregated; no environment values or secrets are returned.
MUTATION_FLAGS = (
    'GARMINAI_PUSH_REHEARSAL_STAGING_ENABLED',
    'GARMINAI_EDGE_BRIDGE_STAGING_ENABLED',
    'GARMINAI_EDGE_RECOVERY_STAGING_ENABLED',
    'GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED',
    'GARMINAI_EDGE_MONITOR_STAGING_ENABLED',
)
LEGACY_LIVE_FLAG = 'GARMINAI_GARMIN_PUSH_ENABLED'


def _operator_state(env: Mapping[str, str]) -> dict:
    """Only unset or literal 0 counts as safe inactive configuration.

    An unexpected value is treated as a review condition, even if the older
    tool currently interprets it as disabled. No credentials are inspected.
    """
    nonzero = tuple(flag for flag in MUTATION_FLAGS
                    if env.get(flag, '') not in ('', '0'))
    legacy = env.get(LEGACY_LIVE_FLAG, '') not in ('', '0')
    return {
        'synthetic_mutation_flags_disabled': not nonzero,
        'active_or_noncanonical_synthetic_flag_count': len(nonzero),
        'legacy_live_push_request_absent': not legacy,
        'configuration_review_required': bool(nonzero or legacy),
    }


def public_operational_report(env: Mapping[str, str] | None = None) -> dict:
    """Public endpoint: configuration-only, no D1, Neon or subject lookup."""
    e = os.environ if env is None else env
    flags = _operator_state(e)
    return {
        'version': VERSION,
        'mode': 'SYNTHETIC_OPERATIONAL_CONFIG_READ_ONLY',
        'operator_synthetic_test_flags_disabled': flags['synthetic_mutation_flags_disabled'],
        'legacy_live_push_request_absent': flags['legacy_live_push_request_absent'],
        'operator_configuration_review_required': flags['configuration_review_required'],
        'private_subject_checks_via_authenticated_mcp_only': True,
        'recovery_integrity_fixture_distinct_from_monitor_fixture': True,
        'new_neon_migration_required': False,
        'new_cloudflare_migration_required': False,
        'new_cloudflare_worker_deploy_required': False,
        'automatic_retry_enabled': False,
        'real_garmin_push_enabled': False,
        'real_garmin_activities_used': False,
        'ai_data_sharing_enabled': False,
        'production_readiness': 'BLOCKED',
        'next': ('Call get_synthetic_operational_readiness through authenticated '
                 'GarminAI MCP; this public endpoint does not audit D1 or Neon.'),
    }


async def public_operational_readiness(_request):
    return JSONResponse(public_operational_report(), headers={
        'cache-control': 'no-store', 'x-content-type-options': 'nosniff'})


def _base_report(flags: dict) -> dict:
    return {
        'version': VERSION, 'mode': MODE,
        'read_only': True, 'subject_scoped': True,
        'synthetic_only': True, 'real_garmin_activities_used': False,
        'garmin_push_enabled': False, 'ai_data_sharing_enabled': False,
        'automatic_retry_enabled': False,
        'production_readiness': 'BLOCKED',
        'private_live_beta_authorized': False,
        'real_garmin_sender_verified': False,
        'real_webhook_delivery_verified': False,
        'legal_ai_sharing_review_complete': False,
        'live_blocking_reasons': list(BLOCKERS),
        'operator_synthetic_test_flags_disabled': flags['synthetic_mutation_flags_disabled'],
        'legacy_live_push_request_absent': flags['legacy_live_push_request_absent'],
        'operator_configuration_review_required': flags['configuration_review_required'],
        'recovery_integrity_fixture_distinct_from_monitor_fixture': True,
        'monitor_neon_independently_queried': False,
    }


def _integrity_state(result) -> str:
    """v1.1.8 RLS Neon evidence only. Never treat D1 ACK alone as proof."""
    if not isinstance(result, dict):
        return 'CHECK_UNAVAILABLE'
    if (result.get('status') == 'VERIFIED_ACKED'
            and result.get('neon_independently_queried') is True
            and result.get('receipt_consistent') is True
            and result.get('d1_delivery_state') == 'ACKED_SYNTHETIC'
            and result.get('neon_receipt_state') == 'MATCHED'):
        return 'VERIFIED_ACKED'
    if result.get('status') in (
        'ACKED_NEON_MISSING', 'ACKED_NEON_MISMATCH', 'NEON_WITHOUT_D1',
        'PENDING_NEON_MISMATCH',
    ):
        return 'INCONSISTENT'
    if result.get('status') in ('NOT_STARTED', 'PENDING_WITHOUT_NEON',
                                'NEON_COMMITTED_ACK_PENDING'):
        return 'NOT_FINALIZED'
    return 'CHECK_UNAVAILABLE'


def _monitor_state(result) -> tuple[str, str, int | None, str]:
    """v1.1.11 D1-only fixed receipt; never assert its Neon row was audited."""
    if not isinstance(result, dict):
        return 'CHECK_UNAVAILABLE', 'CHECK_UNAVAILABLE', None, 'UNAVAILABLE'
    if result.get('status') == 'NOT_STARTED':
        return 'NOT_STARTED', 'NONE', 0, 'UNAVAILABLE'
    if result.get('status') != 'OK':
        return 'CHECK_UNAVAILABLE', 'CHECK_UNAVAILABLE', None, 'UNAVAILABLE'
    status = result.get('delivery_state')
    acknowledged = result.get('d1_acknowledged')
    attempts = result.get('d1_claim_attempts')
    remaining = result.get('remaining_attempts')
    attention = result.get('attention')
    age = result.get('age_bucket')
    if (status not in ('PENDING_SYNTHETIC', 'ACKED_SYNTHETIC')
            or type(acknowledged) is not bool
            or acknowledged != (status == 'ACKED_SYNTHETIC')
            or type(attempts) is not int or not (0 <= attempts <= 4)
            or type(remaining) is not int or remaining != 4 - attempts
            or attention not in ('NONE', 'PENDING_SYNTHETIC',
                                 'PENDING_AGED_REVIEW', 'ATTEMPT_LIMIT_REACHED')
            or age not in ('UNDER_30M', '30M_TO_24H', 'OVER_24H')
            or (status == 'ACKED_SYNTHETIC' and attention != 'NONE')):
        return 'CHECK_UNAVAILABLE', 'CHECK_UNAVAILABLE', None, 'UNAVAILABLE'
    return status, attention, attempts, age


def operational_for_principal(principal, *, env=None, monitor=None, integrity=None):
    """Private MCP: subject-bound D1 + independent v1.1.8 read-only Neon audit.

    `monitor` and `integrity` are injection-only for offline tests. No writes,
    no retry calls and no real Garmin Activity API. Exceptions are sanitized.
    """
    e = os.environ if env is None else env
    flags = _operator_state(e)
    base = _base_report(flags)
    if not isinstance(principal, VerifiedPrincipal):
        return {**base, 'status': 'AUTH_REQUIRED', 'operational_state': 'INDETERMINATE',
                'previous_recovery_fixture_integrity': 'NOT_CHECKED',
                'monitor_fixture_d1_delivery': 'NOT_CHECKED',
                'attention': 'AUTH_REQUIRED'}

    if flags['configuration_review_required']:
        # Do not perform any remote read until operator flags are normalized.
        return {**base, 'status': 'OPERATOR_CONFIG_REVIEW_REQUIRED',
                'operational_state': 'REVIEW_REQUIRED',
                'previous_recovery_fixture_integrity': 'NOT_CHECKED',
                'monitor_fixture_d1_delivery': 'NOT_CHECKED',
                'attention': 'RESTORE_TEST_FLAGS_TO_ZERO'}

    try:
        if integrity is None:
            from .garmin_delivery_integrity_v1110 import integrity_for_principal
            evidence = integrity_for_principal(principal, env=e)
        else:
            evidence = integrity(principal, env=e)
    except Exception:
        evidence = None
    try:
        if monitor is None:
            from .garmin_delivery_monitor_v1111 import monitor_for_principal
            receipt = monitor_for_principal(principal, env=e)
        else:
            receipt = monitor(principal, env=e)
    except Exception:
        receipt = None

    integrity_status = _integrity_state(evidence)
    monitor_status, attention, attempts, age = _monitor_state(receipt)

    if integrity_status == 'VERIFIED_ACKED' and monitor_status == 'ACKED_SYNTHETIC':
        state, requested = 'SYNTHETIC_BASELINE_VERIFIED', 'NONE'
    elif integrity_status == 'INCONSISTENT' or attention in (
            'PENDING_AGED_REVIEW', 'ATTEMPT_LIMIT_REACHED'):
        state, requested = 'REVIEW_REQUIRED', 'OPERATOR_REVIEW_REQUIRED'
    elif integrity_status == 'CHECK_UNAVAILABLE' or monitor_status == 'CHECK_UNAVAILABLE':
        state, requested = 'INDETERMINATE', 'CHECK_UNAVAILABLE'
    else:
        state, requested = 'REVIEW_REQUIRED', 'SYNTHETIC_LAB_NOT_FINALIZED'

    report = {**base,
              'status': 'OK' if state == 'SYNTHETIC_BASELINE_VERIFIED' else state,
              'operational_state': state,
              'attention': requested,
              'previous_recovery_fixture_integrity': integrity_status,
              'previous_recovery_neon_independently_queried': (
                  integrity_status == 'VERIFIED_ACKED'),
              'monitor_fixture_d1_delivery': monitor_status,
              'monitor_attention': attention,
              'monitor_age_bucket': age,
              }
    if attempts is not None:
        report['monitor_d1_claim_attempts'] = attempts
    return report


def operational_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return operational_for_principal(_principal_from_context(ctx))
