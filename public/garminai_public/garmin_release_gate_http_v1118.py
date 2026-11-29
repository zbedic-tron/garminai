"""v1.1.18 read-only HTTP + verified MCP adapter for offline source policy.

This inspects ONLY fixed source files in the local deployed checkout.
It does not authenticate Garmin webhook senders, open POST, or alter storage.
"""
from __future__ import annotations

from pathlib import Path

from starlette.responses import JSONResponse

from .garmin_release_gate_v1118 import VERSION, inspect_sources, read_repo_sources
from .identity import VerifiedPrincipal


def public_release_gate_report() -> dict:
    """Compute a bounded, redacted local source snapshot on demand."""
    try:
        project_root = Path(__file__).resolve().parents[2]
        result = inspect_sources(read_repo_sources(project_root))
    except (OSError, UnicodeError, ValueError):
        result = {
            "version": VERSION,
            "mode": "OFFLINE_GARMIN_PUSH_RELEASE_GATE",
            "read_only": True,
            "status": "STATIC_GATE_FAILED",
            "error_codes": ["CHECKOUT_SOURCES_UNAVAILABLE"],
            "release_candidate_meets_static_policy": False,
        }
    return {
        **result,
        "read_only": True,
        "inspection_scope": "DEPLOYED_LOCAL_SOURCE_FILES_ONLY",
        "inspection_is_garmin_sender_authentication": False,
        "http_endpoint_grants_production_access": False,
        "evidence_gates_verified": 0,
        "evidence_gates_total": 6,
        "production_readiness": "BLOCKED",
        "live_garmin_push_enabled": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "neon_independently_queried": False,
        "new_neon_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "next": "OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED",
    }


def require_release_gate_pass() -> None:
    """Fail startup closed if the deployed source guard drifts or is missing.

    This check runs before accepting public HTTP requests in the ASGI lifespan;
    it is not proof of real Garmin sender identity or an external security audit.
    """
    if public_release_gate_report().get("status") != "STATIC_GATE_PASS":
        raise RuntimeError("GARMIN_RELEASE_SECURITY_GATE_BLOCKED")


async def public_release_gate_status(_request):
    return JSONResponse(public_release_gate_report(), headers={
        "cache-control": "no-store", "x-content-type-options": "nosniff",
    })


def release_gate_for_principal(principal) -> dict:
    if not isinstance(principal, VerifiedPrincipal):
        return {
            "version": VERSION, "status": "AUTH_REQUIRED", "read_only": True,
            "subject_scoped": False, "production_readiness": "BLOCKED",
        }
    return {
        **public_release_gate_report(),
        "subject_scoped": True,
        "authenticated_mcp": True,
    }


def release_gate_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return release_gate_for_principal(_principal_from_context(ctx))
