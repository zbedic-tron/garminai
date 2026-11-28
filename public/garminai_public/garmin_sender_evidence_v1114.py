"""v1.1.14: read-only, fail-closed Garmin sender evidence contract.

This module does NOT authenticate Garmin webhook senders. Evidence is not
accepted from HTTP headers, environment flags, user OAuth, or test IPs.
All evidence gates remain unverified until a separate officially authorized
partner-specific mechanism and live validation have been established.
No network calls, databases, state mutation, real activity processing or POST.
"""
from __future__ import annotations

from collections.abc import Mapping
import os

from starlette.responses import JSONResponse

from .garmin_sender_trust_v1113 import (
    EVIDENCE_GATES, public_sender_trust_report, sender_trust_for_principal,
)

VERSION = '1.1.14'
MODE = 'GARMIN_SENDER_EVIDENCE_CONTRACT_READ_ONLY'

# These are requirements, not verified claims. This mapping never loads private
# partner documentation or allows an environment variable to certify a gate.
GATE_EVIDENCE = {
    'GARMIN_PUSH_PARTNER_AUTH_MECHANISM_DOCUMENTED': 'OFFICIAL_PARTNER_SPEC_REVIEW',
    'TRUSTED_EDGE_CLIENT_ORIGIN_VALIDATED': 'TRUST_BOUNDARY_AND_ORIGIN_TEST',
    'GARMIN_SENDER_AUTHENTICATED_END_TO_END': 'OFFICIAL_MECHANISM_NEGATIVE_AND_POSITIVE_TESTS',
    'DURABLE_LIVE_ACK_DEADLINE_TESTED': 'AUTHORIZED_LIVE_DEADLINE_AND_COMMIT_TEST',
    'GARMIN_USER_OWNERSHIP_AND_CONSENT_BOUND': 'VERIFIED_OWNER_AND_CONSENT_REVIEW',
    'GARMIN_CONTRACT_AI_SHARING_REVIEW_COMPLETED': 'PARTNER_CONTRACT_AND_AI_PRIVACY_REVIEW',
}
assert tuple(GATE_EVIDENCE) == EVIDENCE_GATES, 'Sender evidence gates out of sync'


def _contract(base: dict) -> dict:
    # Never interpret operator input, OAuth state, IP provenance or synthetic
    # receipts as sufficient evidence of partner sender authentication.
    return {
        'version': VERSION,
        'mode': MODE,
        'read_only': True,
        'status': 'REVIEW_REQUIRED',
        'attention': ('RESTORE_TEST_FLAGS_TO_ZERO'
                      if base['operator_configuration_review_required']
                      else 'OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED'),
        'official_partner_sender_mechanism': 'NOT_ESTABLISHED',
        'trusted_edge_origin': 'NOT_VERIFIED',
        'sender_provenance': 'NOT_VERIFIED',
        'durable_live_ack_deadline': 'NOT_VALIDATED',
        'garmin_user_consent_binding': 'NOT_VALIDATED',
        'ai_third_party_contract_review': 'PENDING',
        'evidence_gates': [
            {'gate': gate, 'required_evidence': requirement, 'verification': 'PENDING'}
            for gate, requirement in GATE_EVIDENCE.items()
        ],
        'all_sender_evidence_gates_verified': False,
        'production_readiness': 'BLOCKED',
        'private_live_beta_authorized': False,
        'garmin_push_enabled': False,
        'real_garmin_activities_used': False,
        'ai_data_sharing_enabled': False,
        'automatic_retry_enabled': False,
        'cloudflare_worker_scope': 'SYNTHETIC_ONLY',
        'new_neon_migration_required': False,
        'new_cloudflare_migration_required': False,
        'new_cloudflare_worker_deploy_required': False,
        'operator_synthetic_test_flags_disabled': base['operator_synthetic_test_flags_disabled'],
        'operator_configuration_review_required': base['operator_configuration_review_required'],
        'live_blocking_reasons': list(base['live_blocking_reasons']),
        'public_endpoint_authenticates_garmin': False,
    }


def public_evidence_report(env: Mapping[str, str] | None = None) -> dict:
    """Public redacted config only; no identity, source addresses or secrets."""
    e = os.environ if env is None else env
    return _contract(public_sender_trust_report(e))


async def public_sender_evidence(_request):
    return JSONResponse(public_evidence_report(), headers={
        'cache-control': 'no-store', 'x-content-type-options': 'nosniff'})


def evidence_for_principal(principal, *, env: Mapping[str, str] | None = None) -> dict:
    """Authenticated MCP-only operator contract. No tenant records read."""
    e = os.environ if env is None else env
    prior = sender_trust_for_principal(principal, env=e)
    result = _contract(prior)
    if prior['status'] == 'AUTH_REQUIRED':
        return {
            **result, 'status': 'AUTH_REQUIRED', 'attention': 'AUTH_REQUIRED',
            'subject_scoped': False, 'authenticated_mcp': False,
        }
    return {
        **result, 'subject_scoped': True, 'authenticated_mcp': True,
        'neon_independently_queried': False,
        'garmin_endpoint_configuration_should_remain_disabled': True,
        'live_webhook_ack_not_authorized': True,
    }


def evidence_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return evidence_for_principal(_principal_from_context(ctx))
