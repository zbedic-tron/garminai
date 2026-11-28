"""v1.1.13: fail-closed Garmin push sender-trust evidence inventory.

This is NOT a Garmin webhook authenticator. It cannot assert that the
partner supplies a signature, guarantee an IP, or accept any activity.
Public endpoint contains only configuration and gap codes; authenticated
MCP adds a separate operator-context assessment, but never accesses D1,
Neon, Garmin, tokens, client IPs, or activity payloads.

Do not wire any of these diagnostics into the POST push route handlers.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from collections.abc import Iterable

from starlette.responses import JSONResponse

from .identity import VerifiedPrincipal
from .garmin_operational_readiness_v1112 import _operator_state
from .garmin_push_readiness_v114 import BLOCKERS
from .garmin_sender_review_v111 import review_asgi_source

VERSION = '1.1.13'
EVIDENCE_GATES = (
    'GARMIN_PUSH_PARTNER_AUTH_MECHANISM_DOCUMENTED',
    'TRUSTED_EDGE_CLIENT_ORIGIN_VALIDATED',
    'GARMIN_SENDER_AUTHENTICATED_END_TO_END',
    'DURABLE_LIVE_ACK_DEADLINE_TESTED',
    'GARMIN_USER_OWNERSHIP_AND_CONSENT_BOUND',
    'GARMIN_CONTRACT_AI_SHARING_REVIEW_COMPLETED',
)
# No stored evidence currently exists for these gates. This deliberately
# cannot be changed by an environment flag or an HTTP header.


def _report_base(env: Mapping[str, str]) -> dict:
    flags = _operator_state(env)
    return {
        'version': VERSION,
        'mode': 'GARMIN_SENDER_TRUST_EVIDENCE_READ_ONLY',
        'read_only': True,
        'production_readiness': 'BLOCKED',
        'private_live_beta_authorized': False,
        'garmin_push_enabled': False,
        'real_garmin_activities_used': False,
        'ai_data_sharing_enabled': False,
        'automatic_retry_enabled': False,
        'cloudflare_worker_scope': 'SYNTHETIC_ONLY',
        'sender_authentication_verified': False,
        'trusted_client_origin_verified': False,
        'sender_signature_scheme_verified': False,
        'signature_scheme_available_from_public_docs': 'NOT_ESTABLISHED',
        'http_forwarded_headers_prove_sender': False,
        'socket_ip_or_cidr_alone_proves_sender': False,
        'oauth_user_link_proves_webhook_sender': False,
        'garmin_partner_auth_spec_required': True,
        'all_sender_evidence_gates_verified': False,
        'pending_evidence_gates': list(EVIDENCE_GATES),
        'live_blocking_reasons': list(BLOCKERS),
        'operator_synthetic_test_flags_disabled': flags['synthetic_mutation_flags_disabled'],
        'legacy_live_push_request_absent': flags['legacy_live_push_request_absent'],
        'operator_configuration_review_required': flags['configuration_review_required'],
        'new_neon_migration_required': False,
        'new_cloudflare_migration_required': False,
        'new_cloudflare_worker_deploy_required': False,
    }


def public_sender_trust_report(env: Mapping[str, str] | None = None) -> dict:
    """Public configuration-only snapshot. No private tenant or DB queries."""
    e = os.environ if env is None else env
    return {
        **_report_base(e),
        'public_endpoint_authenticates_garmin': False,
        'private_audit_via_authenticated_mcp_only': True,
        'next': ('Use get_garmin_sender_trust_audit via authenticated MCP; '
                 'obtain the official partner-specific push authentication '
                 'contract before implementing any live ingress.'),
    }


async def public_sender_trust(_request):
    return JSONResponse(public_sender_trust_report(), headers={
        'cache-control': 'no-store', 'x-content-type-options': 'nosniff'})


def sender_trust_for_principal(principal, *, env: Mapping[str, str] | None = None) -> dict:
    """Authenticated read-only checklist; never claims independent evidence."""
    e = os.environ if env is None else env
    base = _report_base(e)
    if not isinstance(principal, VerifiedPrincipal):
        return {**base, 'status': 'AUTH_REQUIRED', 'attention': 'AUTH_REQUIRED',
                'subject_scoped': False}
    return {
        **base,
        'status': 'REVIEW_REQUIRED',
        'attention': ('RESTORE_TEST_FLAGS_TO_ZERO' if base['operator_configuration_review_required']
                      else 'OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED'),
        'subject_scoped': True,
        'neon_independently_queried': False,
        'garmin_endpoint_configuration_should_remain_disabled': True,
        'live_webhook_ack_not_authorized': True,
    }


def sender_trust_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return sender_trust_for_principal(_principal_from_context(ctx))


def offline_source_claim_probe(scope: dict, headers: Iterable[tuple[bytes, bytes]],
                               *, reference_ranges: Iterable[str] = ()) -> dict:
    """Offline negative-case test helper, NEVER a positive authorization verdict.

    Caller-controlled strings, client IPs, and optional TEST-NET CIDRs are not
    put in returned JSON or logs. The reference ranges are test-injected only.
    A match is a *review fact*, not authentication or an ingest permission.
    """
    reviewed = review_asgi_source(scope, headers, reference_ranges)
    return {
        'status': 'BLOCKED', 'sender_authenticated': False,
        'live_ingress_allowed': False,
        'socket_cidr_match_only': reviewed.matches_reference_range,
        'proxy_headers_present': reviewed.proxy_headers_present,
        'reason': reviewed.reason,
    }
