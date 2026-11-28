"""v1.1.17 ASGI lockdown defense-in-depth and fail-closed regression.

No live Garmin requests, Neon, D1, network services or secrets.
"""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_http_staging import garmin_push_disabled
from garminai_public.garmin_production_lock_v1117 import (
    VERSION, MODE, PUSH_PATHS, PUSH_SUFFIXES, GarminPushLockdown,
    is_protected_path, lockdown_snapshot, public_lockdown_report,
    public_lockdown_status, lockdown_for_principal,
)


def real_app():
    from garminai_public.http_server import app
    return app


def verified():
    v = DemoIdentityVerifier(b"v1117-fake-test-key-not-production-aaaaaaaaaaaa")
    return v.verify(v.issue_for_test("synthetic-reviewer"))


class TestProductionLockdown(unittest.TestCase):
    def test_version_and_mode(self):
        self.assertEqual(VERSION, "1.1.17")
        self.assertEqual(MODE, "IN_PROCESS_GARMIN_PUSH_LOCKDOWN_READ_ONLY")

    def test_exactly_seven_existing_routes(self):
        self.assertEqual(len(PUSH_PATHS), 7)
        self.assertEqual(len(PUSH_SUFFIXES), 7)

    def test_protected_path_segment_boundary(self):
        for p in ("/garmin/push", "/garmin/push/", "/garmin/push/new",
                  "/GARMIN/PUSH/activities", "/garmin/push/unknown"):
            with self.subTest(path=p):
                self.assertTrue(is_protected_path(p))
        for p in ("/garmin/push-notification", "/garmin/oauth/authorize",
                  "/mcp-oauth-staging", "/", "garmin/push", None, 123):
            with self.subTest(path=str(p)):
                self.assertFalse(is_protected_path(p))

    def test_actual_app_has_lockdown(self):
        report = lockdown_snapshot(real_app())
        self.assertTrue(report["asgi_lockdown_middleware_installed"])
        self.assertTrue(report["existing_push_routes_unchanged"])
        self.assertFalse(report["unexpected_push_route_present"])
        self.assertEqual(report["status"], "LOCKED_ROUTE_SNAPSHOT")
        self.assertEqual(report["expected_existing_push_routes"], 7)

    def test_any_future_push_handler_cannot_consume_request(self):
        calls = []
        async def accidental_live_handler(request):
            calls.append(request.url.path)
            return JSONResponse({"accepted": True}, status_code=200)
        app = Starlette(
            routes=[Route("/garmin/push/new", accidental_live_handler,
                          methods=["POST", "PUT", "PATCH", "DELETE"])],
            middleware=[Middleware(GarminPushLockdown)],
        )
        with TestClient(app) as client:
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                with self.subTest(method=method):
                    response = client.request(
                        method, "/garmin/push/new", content=b'{"SYNTHETIC":true}',
                        headers={"x-forwarded-for": "192.0.2.8",
                                 "authorization": "Bearer SYNTHETIC_FAKE",
                                 "x-edge-verified": "true"},
                    )
                    self.assertEqual(response.status_code, 503)
                    self.assertEqual(response.json()["error"], "garmin_push_not_enabled")
                    self.assertNotIn("SYNTHETIC", response.text)
                    self.assertEqual(response.headers.get("cache-control"), "no-store")
        self.assertEqual(calls, [])

    def test_lockdown_blocks_garmin_push_prefix_even_without_route(self):
        app = Starlette(routes=[], middleware=[Middleware(GarminPushLockdown)])
        with TestClient(app) as client:
            for path in ("/garmin/push", "/garmin/push/unknown",
                         "/GARMIN/PUSH/activities"):
                with self.subTest(path=path):
                    self.assertEqual(client.post(path).status_code, 503)

    def test_lockdown_does_not_intercept_oauth_post(self):
        calls = []
        async def oauth(request):
            calls.append(True)
            return JSONResponse({"test": "SYNTHETIC"})
        app = Starlette(
            routes=[Route("/garmin/oauth/authorize", oauth, methods=["POST"])],
            middleware=[Middleware(GarminPushLockdown)],
        )
        with TestClient(app) as client:
            r = client.post("/garmin/oauth/authorize", json={"kind": "SYNTHETIC"})
            self.assertEqual(r.status_code, 200)
        self.assertEqual(calls, [True])

    def test_inspection_fails_when_middleware_missing(self):
        routes = [Route(p, garmin_push_disabled, methods=["POST"]) for p in PUSH_PATHS]
        app = Starlette(routes=routes)
        r = lockdown_snapshot(app)
        self.assertFalse(r["asgi_lockdown_middleware_installed"])
        self.assertEqual(r["status"], "ROUTE_DRIFT_REVIEW_REQUIRED")
        self.assertEqual(r["production_readiness"], "BLOCKED")

    def test_inspection_fails_when_route_handler_replaced(self):
        async def invalid_handler(_request):
            return JSONResponse({"ok": True})
        routes = [
            Route(p, invalid_handler if p.endswith("/activities") else garmin_push_disabled,
                  methods=["POST"]) for p in PUSH_PATHS
        ]
        app = Starlette(routes=routes, middleware=[Middleware(GarminPushLockdown)])
        r = lockdown_snapshot(app)
        self.assertFalse(r["existing_push_routes_unchanged"])
        self.assertEqual(r["status"], "ROUTE_DRIFT_REVIEW_REQUIRED")

    def test_inspection_fails_on_unexpected_push_route(self):
        routes = [Route(p, garmin_push_disabled, methods=["POST"]) for p in PUSH_PATHS]
        routes.append(Route("/garmin/push/new", garmin_push_disabled, methods=["POST"]))
        app = Starlette(routes=routes, middleware=[Middleware(GarminPushLockdown)])
        r = lockdown_snapshot(app)
        self.assertTrue(r["unexpected_push_route_present"])
        self.assertEqual(r["status"], "ROUTE_DRIFT_REVIEW_REQUIRED")

    def test_inspection_fails_on_duplicate_push_route(self):
        routes = [Route(p, garmin_push_disabled, methods=["POST"]) for p in PUSH_PATHS]
        routes.append(Route("/garmin/push/activities", garmin_push_disabled, methods=["POST"]))
        app = Starlette(routes=routes, middleware=[Middleware(GarminPushLockdown)])
        r = lockdown_snapshot(app)
        self.assertEqual(r["status"], "ROUTE_DRIFT_REVIEW_REQUIRED")

    def test_inspection_fails_when_route_allows_extra_method(self):
        routes = [
            Route(p, garmin_push_disabled,
                  methods=["POST", "GET"] if p.endswith("/activities") else ["POST"])
            for p in PUSH_PATHS
        ]
        app = Starlette(routes=routes, middleware=[Middleware(GarminPushLockdown)])
        r = lockdown_snapshot(app)
        self.assertFalse(r["existing_push_routes_unchanged"])

    def test_public_report_is_same_process_metadata_only(self):
        r = public_lockdown_report()
        self.assertEqual(r["status"], "LOCKED_ROUTE_SNAPSHOT")
        self.assertEqual(r["runtime_scope"], "THIS_PROCESS_ASGI_ROUTE_METADATA_ONLY")
        self.assertEqual(r["production_readiness"], "BLOCKED")
        self.assertFalse(r["independent_live_ingress_proven"])
        self.assertFalse(r["garmin_sender_authenticated"])
        self.assertFalse(r["live_garmin_push_enabled"])
        self.assertEqual(r["sender_evidence_gates_verified"], 0)

    def test_env_flags_cannot_unlock_asgi_middleware(self):
        with patch.dict("os.environ", {
            "GARMINAI_GARMIN_PUSH_ENABLED": "1",
            "GARMIN_SENDER_AUTHENTICATION_VERIFIED": "1",
            "GARMINAI_TRUST_CLOUDFLARE_IP": "1",
            "GARMIN_CLIENT_SECRET": "SYNTHETIC_NO_LEAK",
        }):
            r = public_lockdown_report()
            self.assertEqual(r["production_readiness"], "BLOCKED")
            self.assertFalse(r["live_garmin_push_enabled"])
            self.assertNotIn("SYNTHETIC_NO_LEAK", json.dumps(r))

    def test_public_report_no_personal_or_secret_data(self):
        r = json.dumps(public_lockdown_report())
        for marker in ("DATABASE_URL", "GARMIN_CLIENT_SECRET", "Authorization",
                       "userId", "Bearer ", "X-Forwarded-For"):
            self.assertNotIn(marker, r)

    def test_get_only_public_status(self):
        app = Starlette(routes=[Route("/garmin/ingress/production-lock", public_lockdown_status)])
        with TestClient(app) as client:
            r = client.get("/garmin/ingress/production-lock")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers["cache-control"], "no-store")
            self.assertEqual(r.headers["x-content-type-options"], "nosniff")
            self.assertEqual(r.json()["status"], "LOCKED_ROUTE_SNAPSHOT")
            self.assertEqual(client.post("/garmin/ingress/production-lock").status_code, 405)

    def test_private_mcp_rejects_unverified_principal(self):
        for principal in (None, object(), {"subject": "test"}, "synthetic"):
            with self.subTest(kind=type(principal).__name__):
                r = lockdown_for_principal(principal)
                self.assertEqual(r["status"], "AUTH_REQUIRED")
                self.assertFalse(r["subject_scoped"])
                self.assertEqual(r["production_readiness"], "BLOCKED")

    def test_private_mcp_verified_principal_reports_blocked(self):
        r = lockdown_for_principal(verified())
        self.assertTrue(r["authenticated_mcp"])
        self.assertTrue(r["subject_scoped"])
        self.assertEqual(r["status"], "LOCKED_ROUTE_SNAPSHOT")
        self.assertEqual(r["production_readiness"], "BLOCKED")

    def test_all_seven_existing_live_routes_are_still_denied(self):
        with TestClient(real_app()) as client:
            for path in PUSH_PATHS:
                with self.subTest(path=path):
                    r = client.post(path, content=b'{"SYNTHETIC":true}')
                    self.assertEqual(r.status_code, 503)
                    self.assertEqual(r.json()["error"], "garmin_push_not_enabled")

    def test_http_mcp_guard_wiring(self):
        root = Path(__file__).resolve().parents[1] / "garminai_public"
        http = (root / "http_server.py").read_text()
        mcp = (root / "mcp_oauth_demo.py").read_text()
        self.assertEqual(http.count('"version":"1.1.17"'), 2)
        self.assertIn("Middleware(GarminPushLockdown)", http)
        self.assertIn('Route("/garmin/ingress/production-lock", public_lockdown_status)', http)
        self.assertIn("def get_garmin_production_lockdown(ctx: Context)", mcp)
        for suffix in PUSH_SUFFIXES:
            self.assertIn(f'Route("/garmin/push/{suffix}", garmin_push_disabled', http)

    def test_guard_does_not_import_network_database_or_garmin_api(self):
        src = (Path(__file__).resolve().parents[1] /
               "garminai_public/garmin_production_lock_v1117.py").read_text()
        for marker in ("import requests", "import httpx", "import psycopg",
                       "DATABASE_URL", "GARMIN_CLIENT_SECRET", "GarminClient"):
            self.assertNotIn(marker, src)


if __name__ == "__main__":
    unittest.main()
