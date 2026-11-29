"""GarminAI v1.1.18 offline release gate contract + mutation tests."""
from __future__ import annotations

import unittest
from pathlib import Path

from garminai_public.garmin_release_gate_v1118 import (
    FILES, PUSH_PATHS, inspect_sources, read_repo_sources,
)


# Isolated sample matches the relevant v1.1.17 AST shape but is entirely fictional.
# Real repo source is checked separately by test_repository_release_invariants.
SOURCE_HTTP = '''from starlette.applications import Starlette
from starlette.routing import Route, Mount
from starlette.middleware import Middleware
from .garmin_production_lock_v1117 import GarminPushLockdown
from .garmin_http_staging import garmin_push_disabled
app = Starlette(routes=[
    Route("/garmin/push/activities", garmin_push_disabled, methods=["POST"]),
    Route("/garmin/push/activity-details", garmin_push_disabled, methods=["POST"]),
    Route("/garmin/push/activity-files", garmin_push_disabled, methods=["POST"]),
    Route("/garmin/push/manually-updated", garmin_push_disabled, methods=["POST"]),
    Route("/garmin/push/moveiq", garmin_push_disabled, methods=["POST"]),
    Route("/garmin/push/deregistrations", garmin_push_disabled, methods=["POST"]),
    Route("/garmin/push/permissions-change", garmin_push_disabled, methods=["POST"]),
    Mount("/", app=object()),
], middleware=[Middleware(GarminPushLockdown)])
'''
SOURCE_HANDLER = '''from starlette.responses import JSONResponse
async def garmin_push_disabled(_request):
    return JSONResponse({'error':'garmin_push_not_enabled', 'message':'Under review'},
                        status_code=503, headers={'cache-control':'no-store'})
'''
SOURCE_GUARD = '''from starlette.responses import JSONResponse
PUSH_PREFIX = "/garmin/push"
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
def is_protected_path(path):
    if not isinstance(path, str): return False
    lower = path.casefold()
    return lower == PUSH_PREFIX or lower.startswith(PUSH_PREFIX + "/")
class GarminPushLockdown:
    def __init__(self, app): self.app=app
    async def __call__(self, scope, receive, send):
        if (scope.get("type") == "http" and str(scope.get("method", "")).upper() in UNSAFE_METHODS and is_protected_path(scope.get("path"))):
            response=JSONResponse({'error':'garmin_push_not_enabled'},status_code=503)
            return await response(scope, receive, send)
        return await self.app(scope, receive, send)
'''
SOURCE_MCP = '''from mcp.server.fastmcp import Context
@staging_mcp.tool()
def get_garmin_production_lockdown(ctx: Context) -> dict:
    return lockdown_from_context(ctx)
'''
GOOD = dict(zip(FILES, (SOURCE_HTTP, SOURCE_HANDLER, SOURCE_GUARD, SOURCE_MCP)))


class ReleaseGateTests(unittest.TestCase):
    def check_fail(self, replacements, expected_code):
        changed = GOOD.copy()
        for key, needle, replacement in replacements:
            self.assertIn(needle, changed[key])
            changed[key] = changed[key].replace(needle, replacement, 1)
        r = inspect_sources(changed)
        self.assertEqual(r['status'], 'STATIC_GATE_FAILED')
        self.assertIn(expected_code, r['error_codes'])
        self.assertEqual(r['production_readiness'], 'BLOCKED')
        self.assertFalse(r['live_garmin_push_enabled'])

    def test_nominal_fixture(self):
        self.assertEqual(len(PUSH_PATHS), 7)
        r = inspect_sources(GOOD)
        self.assertEqual(r['status'], 'STATIC_GATE_PASS')
        self.assertEqual(r['error_codes'], [])
        self.assertFalse(r['garmin_sender_authenticated'])
        self.assertFalse(r['trusted_proxy_origin_verified'])

    def test_missing_middleware(self):
        self.check_fail([(FILES[0], ', middleware=[Middleware(GarminPushLockdown)]', '')], 'LOCKDOWN_MIDDLEWARE_MISSING')

    def test_wrong_middleware_outer_order(self):
        self.check_fail([(FILES[0], 'middleware=[Middleware(GarminPushLockdown)]', 'middleware=[Middleware(Unsafe),Middleware(GarminPushLockdown)]')], 'LOCKDOWN_NOT_FIRST_MIDDLEWARE')

    def test_duplicate_middleware(self):
        self.check_fail([(FILES[0], 'middleware=[Middleware(GarminPushLockdown)]', 'middleware=[Middleware(GarminPushLockdown), Middleware(GarminPushLockdown)]')], 'LOCKDOWN_DUPLICATE_OR_AMBIGUOUS')

    def test_unexpected_live_route(self):
        self.check_fail([(FILES[0], 'Mount("/", app=object()),', 'Route("/garmin/push/live", unsafe, methods=["POST"]), Mount("/", app=object()),')], 'UNEXPECTED_PUSH_ROUTE')

    def test_unknown_push_mount(self):
        self.check_fail([(FILES[0], 'Mount("/", app=object()),', 'Mount("/garmin/push", app=object()), Mount("/", app=object()),')], 'UNEXPECTED_PUSH_MOUNT')

    def test_handler_replacement(self):
        self.check_fail([(FILES[0], 'Route("/garmin/push/activities", garmin_push_disabled', 'Route("/garmin/push/activities", live_handler')], 'PUSH_HANDLER_CHANGED')

    def test_method_drift(self):
        self.check_fail([(FILES[0], 'Route("/garmin/push/activities", garmin_push_disabled, methods=["POST"])', 'Route("/garmin/push/activities", garmin_push_disabled, methods=["GET", "POST"])')], 'PUSH_METHODS_CHANGED')

    def test_missing_expected_route(self):
        self.check_fail([(FILES[0], 'Route("/garmin/push/activities", garmin_push_disabled, methods=["POST"]),', '')], 'EXPECTED_PUSH_ROUTE_MISSING')

    def test_duplicate_route(self):
        old='Route("/garmin/push/activities", garmin_push_disabled, methods=["POST"]),'
        self.check_fail([(FILES[0], old, old+'\n    '+old)], 'PUSH_ROUTE_COUNT_DRIFT')

    def test_dynamic_routes_rejected(self):
        self.check_fail([(FILES[0], 'Mount("/", app=object()),', '*dynamic_routes, Mount("/", app=object()),')], 'DYNAMIC_TOP_LEVEL_ROUTING_UNREVIEWED')

    def test_mutated_disabled_response_status(self):
        self.check_fail([(FILES[1], 'status_code=503', 'status_code=200')], 'DISABLED_HANDLER_STATUS_CHANGED')

    def test_mutated_disabled_error(self):
        self.check_fail([(FILES[1], "'garmin_push_not_enabled'", "'accepted'")], 'DISABLED_HANDLER_ERROR_CHANGED')

    def test_no_disabled_handler(self):
        self.check_fail([(FILES[1], 'def garmin_push_disabled', 'def other_function')], 'DISABLED_HANDLER_MISSING')

    def test_guard_status_changed(self):
        self.check_fail([(FILES[2], 'status_code=503', 'status_code=200')], 'GUARD_STATUS_DRIFT')

    def test_guard_method_set_drift(self):
        self.check_fail([(FILES[2], '"POST", ', '')], 'GUARD_UNSAFE_METHOD_SET_CHANGED')

    def test_guard_removed_path_predicate(self):
        self.check_fail([(FILES[2], 'is_protected_path(scope.get("path"))', 'True')], 'GUARD_PREDICATE_MISSING')

    def test_guard_scope_prefix_changed(self):
        self.check_fail([(FILES[2], 'PUSH_PREFIX = "/garmin/push"', 'PUSH_PREFIX = "/garmin/other"')], 'GUARD_PREFIX_CHANGED')

    def test_guard_casefold_removed(self):
        self.check_fail([(FILES[2], 'path.casefold()', 'path.lower()')], 'GUARD_PATH_CHECK_DRIFT')

    def test_guard_missing(self):
        self.check_fail([(FILES[2], 'class GarminPushLockdown:', 'class OtherGuard:')], 'GUARD_CLASS_MISSING')

    def test_tool_not_registered(self):
        self.check_fail([(FILES[3], '@staging_mcp.tool()', '@unregistered')], 'LOCKDOWN_AUDIT_TOOL_NOT_REGISTERED')

    def test_tool_missing(self):
        self.check_fail([(FILES[3], 'def get_garmin_production_lockdown(', 'def changed_tool(')], 'LOCKDOWN_AUDIT_TOOL_MISSING')

    def test_missing_file(self):
        sources = GOOD.copy()
        del sources[FILES[2]]
        r = inspect_sources(sources)
        self.assertEqual(r['status'], 'STATIC_GATE_FAILED')
        self.assertIn('MISSING_REQUIRED_SOURCE', r['error_codes'])

    def test_malformed_ast(self):
        self.check_fail([(FILES[2], 'class GarminPushLockdown:', 'class GarminPushLockdown')], 'SOURCE_PARSING_FAILED')

    def test_no_raw_source_leak_in_diagnostics(self):
        r = inspect_sources({**GOOD, FILES[1]: GOOD[FILES[1]] + '\nSECRET="NEVER_LEAK"'})
        self.assertNotIn('NEVER_LEAK', str(r))

    def test_no_garmin_io(self):
        gate = Path(__file__).resolve().parents[1] / 'garminai_public' / 'garmin_release_gate_v1118.py'
        src = gate.read_text()
        for forbidden in ('import requests', 'import httpx', 'import psycopg', 'DATABASE_URL', 'GarminClient'):
            self.assertNotIn(forbidden, src)

    def test_repository_release_invariants(self):
        # This is the important CI hook. New test alone is not a release.
        root = Path(__file__).resolve().parents[2]
        missing = [path for path in FILES if not (root / path).is_file()]
        if missing:
            # In a standalone ZIP checkout there is no full app. In the
            # GitHub source checkout all 4 paths must exist; never skip there.
            if (root / '.git').is_dir() or (root / 'public' / 'requirements.txt').exists():
                self.fail('Required project file missing: ' + ','.join(missing))
            self.skipTest('Standalone delta test checkout, not full project checkout')
        report = inspect_sources(read_repo_sources(root))
        self.assertEqual(report['status'], 'STATIC_GATE_PASS', report['error_codes'])
        self.assertEqual(report['production_readiness'], 'BLOCKED')


if __name__ == '__main__':
    unittest.main()
