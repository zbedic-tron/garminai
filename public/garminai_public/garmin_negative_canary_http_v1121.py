"""v1.1.21 read-only synthetic canaries over existing offline guard snapshots."""
from __future__ import annotations

from starlette.responses import JSONResponse

from .garmin_negative_canary_matrix_v1121 import VERSION, inspect_negative_canary_matrix
from .identity import VerifiedPrincipal


def public_negative_canary_report() -> dict:
    """No client-supplied inputs; errors never expose source or exception details."""
    try:
        from .garmin_production_lock_v1117 import public_lockdown_report
        from .garmin_release_gate_http_v1118 import public_release_gate_report
        from .garmin_sender_evidence_readiness_v1119 import public_evidence_readiness_report
        return inspect_negative_canary_matrix({
            "lockdown": public_lockdown_report(),
            "release_gate": public_release_gate_report(),
            "evidence_readiness": public_evidence_readiness_report(),
        })
    except Exception:
        fallback = inspect_negative_canary_matrix(None)
        return {**fallback, "status": "CANARY_MATRIX_REVIEW_REQUIRED",
                "error_codes": sorted(set(fallback["error_codes"] + [
                    "UPSTREAM_OFFLINE_SNAPSHOT_UNAVAILABLE",
                ]))}


async def public_negative_canary_status(_request):
    # Ignore all request headers, query args, path metadata and body.
    return JSONResponse(public_negative_canary_report(), headers={
        "cache-control": "no-store", "x-content-type-options": "nosniff",
    })


def negative_canary_for_principal(principal) -> dict:
    if not isinstance(principal, VerifiedPrincipal):
        return {
            "version": VERSION, "read_only": True, "status": "AUTH_REQUIRED",
            "authenticated_mcp": False, "subject_scoped": False,
            "production_readiness": "BLOCKED", "evidence_gates_verified": 0,
            "evidence_gates_total": 6, "live_garmin_push_enabled": False,
        }
    return {
        **public_negative_canary_report(),
        "authenticated_mcp": True,
        "subject_scoped": True,
        "garmin_endpoint_configuration_should_remain_disabled": True,
    }


def negative_canary_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return negative_canary_for_principal(_principal_from_context(ctx))
