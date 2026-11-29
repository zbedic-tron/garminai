"""GarminAI v1.1.19 read-only, no-intake HTTP and authenticated MCP views."""
from __future__ import annotations

from starlette.responses import JSONResponse

from .garmin_sender_evidence_readiness_v1119 import (
    VERSION, public_evidence_readiness_report,
)
from .identity import VerifiedPrincipal


async def public_evidence_readiness_status(_request):
    # Do not inspect the request, its headers/body, user tokens or query string.
    return JSONResponse(public_evidence_readiness_report(), headers={
        "cache-control": "no-store", "x-content-type-options": "nosniff",
    })


def evidence_readiness_for_principal(principal) -> dict:
    if not isinstance(principal, VerifiedPrincipal):
        return {
            "version": VERSION, "status": "AUTH_REQUIRED", "read_only": True,
            "authenticated_mcp": False, "subject_scoped": False,
            "production_readiness": "BLOCKED", "evidence_gates_verified": 0,
            "evidence_gates_total": 6, "live_garmin_push_enabled": False,
        }
    return {
        **public_evidence_readiness_report(),
        "authenticated_mcp": True, "subject_scoped": True,
        "neon_independently_queried": False,
        "garmin_endpoint_configuration_should_remain_disabled": True,
    }


def evidence_readiness_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return evidence_readiness_for_principal(_principal_from_context(ctx))
