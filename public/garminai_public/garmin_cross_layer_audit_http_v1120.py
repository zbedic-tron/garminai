"""v1.1.20 no-input public HTTP and authenticated MCP consistency diagnostics.

No remote requests, Garmin operations, database reads or artifact ingestion.
The existing v1.1.18 source gate only reads fixed local checkout source files.
"""
from __future__ import annotations

from starlette.responses import JSONResponse

from .garmin_cross_layer_audit_v1120 import VERSION, inspect_cross_layer_snapshots
from .identity import VerifiedPrincipal


def public_cross_layer_audit_report() -> dict:
    """Bounded best-effort local snapshots. Any exception yields a safe failure."""
    try:
        from .garmin_production_lock_v1117 import public_lockdown_report
        from .garmin_release_gate_http_v1118 import public_release_gate_report
        from .garmin_sender_evidence_readiness_v1119 import public_evidence_readiness_report
        return inspect_cross_layer_snapshots({
            "lockdown": public_lockdown_report(),
            "release_gate": public_release_gate_report(),
            "evidence_readiness": public_evidence_readiness_report(),
        })
    except Exception:
        # Deliberately return codes only. Never return exception details or
        # potentially confidential content from a failed dependency.
        fallback = inspect_cross_layer_snapshots(None)
        return {**fallback, "error_codes": sorted(set(fallback["error_codes"] + [
            "UPSTREAM_OFFLINE_SNAPSHOT_UNAVAILABLE",
        ])), "status": "CROSS_LAYER_DRIFT_REVIEW_REQUIRED",
                "cross_layer_consistency_passed": False}


async def public_cross_layer_audit_status(_request):
    # Does not inspect request body, parameters, headers or user identifiers.
    return JSONResponse(public_cross_layer_audit_report(), headers={
        "cache-control": "no-store", "x-content-type-options": "nosniff",
    })


def cross_layer_audit_for_principal(principal) -> dict:
    if not isinstance(principal, VerifiedPrincipal):
        return {
            "version": VERSION,
            "status": "AUTH_REQUIRED",
            "read_only": True,
            "authenticated_mcp": False,
            "subject_scoped": False,
            "production_readiness": "BLOCKED",
            "evidence_gates_verified": 0,
            "evidence_gates_total": 6,
            "live_garmin_push_enabled": False,
        }
    return {
        **public_cross_layer_audit_report(),
        "authenticated_mcp": True,
        "subject_scoped": True,
        "garmin_endpoint_configuration_should_remain_disabled": True,
    }


def cross_layer_audit_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return cross_layer_audit_for_principal(_principal_from_context(ctx))
