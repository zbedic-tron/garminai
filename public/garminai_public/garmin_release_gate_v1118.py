"""GarminAI v1.1.18 offline release regression gate (stdlib, fail closed).

Evaluates source-code structure only. This is a CI contract check, NOT proof of
Garmin sender authentication, proxy provenance, production ACK, or a live test.
No network, filesystem writes, secrets, real activities, or database access.
"""
from __future__ import annotations

import ast
from collections.abc import Mapping
from pathlib import Path

VERSION = "1.1.18"
MODE = "OFFLINE_GARMIN_PUSH_RELEASE_GATE"
ROOT = "public/garminai_public/"
FILES = (
    ROOT + "http_server.py",
    ROOT + "garmin_http_staging.py",
    ROOT + "garmin_production_lock_v1117.py",
    ROOT + "mcp_oauth_demo.py",
)
PUSH_SUFFIXES = (
    "activities", "activity-details", "activity-files", "manually-updated",
    "moveiq", "deregistrations", "permissions-change",
)
PUSH_PATHS = frozenset("/garmin/push/" + name for name in PUSH_SUFFIXES)
REQUIRED_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _name(node: ast.AST) -> str | None:
    return node.id if isinstance(node, ast.Name) else None


def _kw(call: ast.Call, name: str) -> ast.AST | None:
    return next((item.value for item in call.keywords if item.arg == name), None)


def _str(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _is_guard_middleware(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call) and _name(node.func) == "Middleware"
        and len(node.args) == 1 and _name(node.args[0]) == "GarminPushLockdown"
    )


def _route_path(node: ast.AST) -> str | None:
    if isinstance(node, ast.Call) and _name(node.func) in ("Route", "Mount"):
        return _str(node.args[0]) if node.args else None
    return None


def _is_push_prefix(path: str) -> bool:
    p = path.casefold()
    return p == "/garmin/push" or p.startswith("/garmin/push/")


def _find_app(tree: ast.AST) -> ast.Call | None:
    matches = []
    for node in getattr(tree, "body", ()):
        if isinstance(node, ast.Assign):
            if any(isinstance(x, ast.Name) and x.id == "app" for x in node.targets):
                if isinstance(node.value, ast.Call) and _name(node.value.func) == "Starlette":
                    matches.append(node.value)
    return matches[0] if len(matches) == 1 else None


def _inspect_server(tree: ast.AST, errors: set[str]) -> None:
    app = _find_app(tree)
    if app is None:
        errors.add("EXPECTED_SINGLE_STARLETTE_APP_MISSING")
        return
    routes = _kw(app, "routes")
    if not isinstance(routes, (ast.List, ast.Tuple)):
        errors.add("DYNAMIC_TOP_LEVEL_ROUTING_UNREVIEWED")
        return
    middleware = _kw(app, "middleware")
    if not isinstance(middleware, (ast.List, ast.Tuple)):
        errors.add("LOCKDOWN_MIDDLEWARE_MISSING")
    elif not middleware.elts or not _is_guard_middleware(middleware.elts[0]):
        errors.add("LOCKDOWN_NOT_FIRST_MIDDLEWARE")
    elif sum(_is_guard_middleware(x) for x in middleware.elts) != 1:
        errors.add("LOCKDOWN_DUPLICATE_OR_AMBIGUOUS")

    seen: list[str] = []
    for node in routes.elts:
        if not isinstance(node, ast.Call) or _name(node.func) not in ("Route", "Mount"):
            errors.add("DYNAMIC_TOP_LEVEL_ROUTING_UNREVIEWED")
            continue
        path = _route_path(node)
        if path is None:
            errors.add("DYNAMIC_TOP_LEVEL_ROUTING_UNREVIEWED")
            continue
        if not _is_push_prefix(path):
            continue
        if _name(node.func) != "Route":
            errors.add("UNEXPECTED_PUSH_MOUNT")
            continue
        if path not in PUSH_PATHS:
            errors.add("UNEXPECTED_PUSH_ROUTE")
            continue
        seen.append(path)
        if len(node.args) < 2 or _name(node.args[1]) != "garmin_push_disabled":
            errors.add("PUSH_HANDLER_CHANGED")
        methods = _kw(node, "methods")
        if (not isinstance(methods, (ast.List, ast.Tuple))
                or [_str(x) for x in methods.elts] != ["POST"]):
            errors.add("PUSH_METHODS_CHANGED")
    if set(seen) != PUSH_PATHS:
        errors.add("EXPECTED_PUSH_ROUTE_MISSING")
    if len(seen) != len(PUSH_PATHS):
        errors.add("PUSH_ROUTE_COUNT_DRIFT")


def _inspect_disabled_handler(tree: ast.AST, errors: set[str]) -> None:
    functions = [x for x in getattr(tree, "body", ()) if isinstance(x, ast.AsyncFunctionDef)
                 and x.name == "garmin_push_disabled"]
    if len(functions) != 1:
        errors.add("DISABLED_HANDLER_MISSING")
        return
    fn = functions[0]
    returns = [x.value for x in ast.walk(fn) if isinstance(x, ast.Return)]
    if len(returns) != 1 or not isinstance(returns[0], ast.Call):
        errors.add("DISABLED_HANDLER_UNEXPECTED_BODY")
        return
    response = returns[0]
    if _name(response.func) != "JSONResponse":
        errors.add("DISABLED_HANDLER_RESPONSE_CHANGED")
    status = _kw(response, "status_code")
    if not isinstance(status, ast.Constant) or status.value != 503:
        errors.add("DISABLED_HANDLER_STATUS_CHANGED")
    body = response.args[0] if response.args else None
    if not isinstance(body, ast.Dict):
        errors.add("DISABLED_HANDLER_BODY_CHANGED")
        return
    values = {_str(k): _str(v) for k, v in zip(body.keys, body.values)}
    if values.get("error") != "garmin_push_not_enabled":
        errors.add("DISABLED_HANDLER_ERROR_CHANGED")


def _inspect_guard(tree: ast.AST, errors: set[str]) -> None:
    classes = [n for n in getattr(tree, "body", ()) if isinstance(n, ast.ClassDef)
               and n.name == "GarminPushLockdown"]
    if len(classes) != 1:
        errors.add("GUARD_CLASS_MISSING")
        return
    call = [n for n in classes[0].body if isinstance(n, ast.AsyncFunctionDef)
            and n.name == "__call__"]
    if len(call) != 1:
        errors.add("GUARD_CALL_MISSING")
        return
    body = ast.unparse(call[0])
    if "is_protected_path(" not in body or "UNSAFE_METHODS" not in body:
        errors.add("GUARD_PREDICATE_MISSING")
    if "status_code=503" not in body:
        errors.add("GUARD_STATUS_DRIFT")
    if "response(scope, receive, send)" not in body:
        errors.add("GUARD_NOT_SHORT_CIRCUITING")
    if "self.app(scope, receive, send)" not in body:
        errors.add("GUARD_NONPUSH_FORWARDING_CHANGED")

    assignments = {}
    for n in getattr(tree, "body", ()):
        if isinstance(n, ast.Assign):
            for target in n.targets:
                if isinstance(target, ast.Name):
                    assignments[target.id] = n.value
    prefix = assignments.get("PUSH_PREFIX")
    if _str(prefix) != "/garmin/push":
        errors.add("GUARD_PREFIX_CHANGED")
    unsafe = assignments.get("UNSAFE_METHODS")
    methods: set[str] | None = None
    if isinstance(unsafe, ast.Call) and _name(unsafe.func) == "frozenset" and len(unsafe.args) == 1:
        items = unsafe.args[0]
        if isinstance(items, (ast.Set, ast.List, ast.Tuple)):
            vals = [_str(x) for x in items.elts]
            if None not in vals:
                methods = set(vals)
    if methods != REQUIRED_UNSAFE_METHODS:
        errors.add("GUARD_UNSAFE_METHOD_SET_CHANGED")

    probe = next((n for n in getattr(tree, "body", ()) if isinstance(n, ast.FunctionDef)
                  and n.name == "is_protected_path"), None)
    if probe is None:
        errors.add("GUARD_PATH_CHECK_MISSING")
    else:
        s = ast.unparse(probe)
        if "casefold()" not in s or "PUSH_PREFIX" not in s or "startswith(" not in s:
            errors.add("GUARD_PATH_CHECK_DRIFT")


def _inspect_mcp(tree: ast.AST, errors: set[str]) -> None:
    expected = "get_garmin_production_lockdown"
    functions = [x for x in getattr(tree, "body", ()) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and x.name == expected]
    if len(functions) != 1:
        errors.add("LOCKDOWN_AUDIT_TOOL_MISSING")
        return
    decorators = [ast.unparse(x) for x in functions[0].decorator_list]
    if not any("staging_mcp.tool" in x for x in decorators):
        errors.add("LOCKDOWN_AUDIT_TOOL_NOT_REGISTERED")


def inspect_sources(files: Mapping[str, str]) -> dict:
    """Assess source snapshot. Never alter files, trigger deployment or authorize push."""
    errors: set[str] = set()
    parsed = {}
    for path in FILES:
        source = files.get(path)
        if not isinstance(source, str):
            errors.add("MISSING_REQUIRED_SOURCE")
            continue
        try:
            parsed[path] = ast.parse(source, filename="[OFFLINE_FIXTURE]")
        except (SyntaxError, ValueError, TypeError):
            errors.add("SOURCE_PARSING_FAILED")
    if FILES[0] in parsed:
        _inspect_server(parsed[FILES[0]], errors)
    if FILES[1] in parsed:
        _inspect_disabled_handler(parsed[FILES[1]], errors)
    if FILES[2] in parsed:
        _inspect_guard(parsed[FILES[2]], errors)
    if FILES[3] in parsed:
        _inspect_mcp(parsed[FILES[3]], errors)
    return {
        "version": VERSION,
        "mode": MODE,
        "read_only": True,
        "status": "STATIC_GATE_PASS" if not errors else "STATIC_GATE_FAILED",
        "error_codes": sorted(errors),
        "expected_existing_push_routes": len(PUSH_PATHS),
        "release_candidate_meets_static_policy": not errors,
        "production_readiness": "BLOCKED",
        "live_garmin_push_enabled": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "garmin_sender_authenticated": False,
        "trusted_proxy_origin_verified": False,
        "sender_evidence_gates_verified": 0,
        "real_http_requests_tested": False,
        "limitation": "STATIC_AST_POLICY_CHECK_NOT_REAL_INGRESS_SECURITY_PROOF",
    }


def read_repo_sources(project_root: Path) -> dict[str, str]:
    """Read only four known checkout paths; no glob, network or secrets."""
    return {path: (project_root / path).read_text(encoding="utf-8") for path in FILES}
