"""v1.1.17 independent ASGI production-push lockdown and read-only audit.

This is a defense-in-depth veto, NOT a Garmin sender authenticator,
contract review or license to deploy real push. Even a newly added
/garmin/push/* route cannot accept unsafe methods while middleware remains.
No I/O, credentials, database, network, real Garmin data or background work.
"""
from __future__ import annotations

from starlette.responses import JSONResponse
from starlette.routing import Route

from .identity import VerifiedPrincipal

VERSION = "1.1.17"
MODE = "IN_PROCESS_GARMIN_PUSH_LOCKDOWN_READ_ONLY"
PUSH_PREFIX = "/garmin/push"
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
PUSH_SUFFIXES = (
    "activities", "activity-details", "activity-files", "manually-updated",
    "moveiq", "deregistrations", "permissions-change",
)
PUSH_PATHS = frozenset(f"{PUSH_PREFIX}/{suffix}" for suffix in PUSH_SUFFIXES)


def is_protected_path(path: object) -> bool:
    """Use exact segment boundary and case-insensitive matching.

    This denies the canonical Garmin push prefix even for extra paths and
    mixed casing; it does not claim to normalize all possible proxy rewrites.
    """
    if not isinstance(path, str):
        return False
    lower = path.casefold()
    return lower == PUSH_PREFIX or lower.startswith(PUSH_PREFIX + "/")


class GarminPushLockdown:
    """ASGI outer middleware veto for unsafe /garmin/push HTTP requests.

    Does not read request bodies or honor forwarded IP, signature, OAuth or
    any environment flags. Existing POST route handlers also return 503.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if (scope.get("type") == "http"
                and str(scope.get("method", "")).upper() in UNSAFE_METHODS
                and is_protected_path(scope.get("path"))):
            response = JSONResponse(
                {
                    "error": "garmin_push_not_enabled",
                    "message": "Official sender authentication is still under review",
                },
                status_code=503,
                headers={
                    "cache-control": "no-store",
                    "retry-after": "60",
                    "x-content-type-options": "nosniff",
                },
            )
            return await response(scope, receive, send)
        return await self.app(scope, receive, send)


def lockdown_snapshot(app) -> dict:
    """Report configured middleware/routes in THIS process, never test live IO.

    This is a narrow route snapshot, not proof of reverse-proxy behavior or
    authenticated Garmin sender. A positive result never enables production.
    """
    from .garmin_http_staging import garmin_push_disabled

    middleware = getattr(app, "user_middleware", ())
    installed = any(getattr(item, "cls", None) is GarminPushLockdown for item in middleware)
    actual: list[Route] = []
    unexpected = 0
    for route in getattr(app, "routes", ()):
        path = getattr(route, "path", None)
        if is_protected_path(path):
            if path not in PUSH_PATHS or not isinstance(route, Route):
                unexpected += 1
            else:
                actual.append(route)

    actual_paths = {route.path for route in actual}
    exactly_one_each = len(actual) == len(PUSH_PATHS) and actual_paths == PUSH_PATHS
    all_handlers_disabled = exactly_one_each and all(
        route.endpoint is garmin_push_disabled
        and set(route.methods or ()) == {"POST"}
        for route in actual
    )
    observed_lockdown = installed and all_handlers_disabled and unexpected == 0
    return {
        "version": VERSION, "mode": MODE, "read_only": True,
        "status": "LOCKED_ROUTE_SNAPSHOT" if observed_lockdown else "ROUTE_DRIFT_REVIEW_REQUIRED",
        "asgi_lockdown_middleware_installed": installed,
        "expected_existing_push_routes": len(PUSH_PATHS),
        "existing_push_routes_unchanged": all_handlers_disabled,
        "unexpected_push_route_present": unexpected > 0,
        "all_route_checks_passed": observed_lockdown,
        "runtime_scope": "THIS_PROCESS_ASGI_ROUTE_METADATA_ONLY",
        "live_request_authentication_tested": False,
        "trusted_proxy_origin_verified": False,
        "garmin_sender_authenticated": False,
        "independent_live_ingress_proven": False,
        "sender_evidence_gates_verified": 0,
        "sender_evidence_gates_total": 6,
        "production_readiness": "BLOCKED",
        "private_live_beta_authorized": False,
        "live_garmin_push_enabled": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "new_neon_migration_required": False,
        "new_cloudflare_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "new_render_env_change_required": False,
        "neon_independently_queried": False,
        "next": "OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED",
    }


def public_lockdown_report():
    """Delayed local import avoids a module cycle and reads no request data."""
    from .http_server import app
    return lockdown_snapshot(app)


async def public_lockdown_status(_request):
    return JSONResponse(public_lockdown_report(), headers={
        "cache-control": "no-store", "x-content-type-options": "nosniff",
    })


def lockdown_for_principal(principal):
    if not isinstance(principal, VerifiedPrincipal):
        return {
            "version": VERSION, "status": "AUTH_REQUIRED",
            "subject_scoped": False, "read_only": True,
            "production_readiness": "BLOCKED",
        }
    return {
        **public_lockdown_report(),
        "subject_scoped": True, "authenticated_mcp": True,
    }


def lockdown_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return lockdown_for_principal(_principal_from_context(ctx))
