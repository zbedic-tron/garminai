"""v1.1.18 read-only route and MCP evidence checks. No external I/O."""
from pathlib import Path
import unittest
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_release_gate_http_v1118 import (
    public_release_gate_report, public_release_gate_status,
    release_gate_for_principal, require_release_gate_pass,
)


def fixed_test_principal():
    v = DemoIdentityVerifier(b"v1118-local-synthetic-test-principal-secret-1234567")
    return v.verify(v.issue_for_test("synthetic-lab-reviewer"))


class TestReleaseGateHTTP(unittest.TestCase):
    def test_repository_source_gate_passes(self):
        report = public_release_gate_report()
        self.assertEqual(report["status"], "STATIC_GATE_PASS", report.get("error_codes"))
        self.assertTrue(report["release_candidate_meets_static_policy"])
        self.assertEqual(report["production_readiness"], "BLOCKED")
        self.assertFalse(report["inspection_is_garmin_sender_authentication"])

    def test_public_get_only_uncacheable(self):
        app = Starlette(routes=[Route("/garmin/ingress/release-gate", public_release_gate_status)])
        with TestClient(app) as client:
            r = client.get("/garmin/ingress/release-gate")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["status"], "STATIC_GATE_PASS")
            self.assertEqual(r.headers["cache-control"], "no-store")
            self.assertEqual(r.headers["x-content-type-options"], "nosniff")
            self.assertEqual(client.post("/garmin/ingress/release-gate").status_code, 405)

    def test_not_verified_principal_fails_closed(self):
        for value in (None, "fake", {"subject": "synthetic"}, object()):
            with self.subTest(kind=type(value).__name__):
                r = release_gate_for_principal(value)
                self.assertEqual(r["status"], "AUTH_REQUIRED")
                self.assertFalse(r["subject_scoped"])
                self.assertEqual(r["production_readiness"], "BLOCKED")

    def test_verified_principal_does_not_authorize_live_push(self):
        r = release_gate_for_principal(fixed_test_principal())
        self.assertEqual(r["status"], "STATIC_GATE_PASS")
        self.assertTrue(r["subject_scoped"])
        self.assertTrue(r["authenticated_mcp"])
        self.assertFalse(r["live_garmin_push_enabled"])
        self.assertFalse(r["ai_data_sharing_enabled"])
        self.assertFalse(r["automatic_retry_enabled"])
        self.assertEqual(r["evidence_gates_verified"], 0)
        self.assertFalse(r["neon_independently_queried"])

    def test_local_read_failure_reports_only_error_code(self):
        with patch("garminai_public.garmin_release_gate_http_v1118.read_repo_sources", side_effect=OSError("SYNTHETIC_SECRET")):
            r = public_release_gate_report()
        self.assertEqual(r["status"], "STATIC_GATE_FAILED")
        self.assertIn("CHECKOUT_SOURCES_UNAVAILABLE", r["error_codes"])
        self.assertNotIn("SYNTHETIC_SECRET", str(r))
        self.assertEqual(r["production_readiness"], "BLOCKED")

    def test_startup_gate_allows_verified_static_snapshot(self):
        with patch("garminai_public.garmin_release_gate_http_v1118.public_release_gate_report",
                   return_value={"status": "STATIC_GATE_PASS"}):
            self.assertIsNone(require_release_gate_pass())

    def test_startup_gate_refuses_changed_or_unavailable_source(self):
        for status in ("STATIC_GATE_FAILED", None, "OTHER"):
            with self.subTest(status=status):
                with patch("garminai_public.garmin_release_gate_http_v1118.public_release_gate_report",
                           return_value={"status": status}):
                    with self.assertRaisesRegex(RuntimeError, "GARMIN_RELEASE_SECURITY_GATE_BLOCKED"):
                        require_release_gate_pass()

    def test_code_wired_to_read_only_routes_and_22nd_tool(self):
        base = Path(__file__).resolve().parents[1] / "garminai_public"
        http = (base / "http_server.py").read_text(encoding="utf-8")
        mcp = (base / "mcp_oauth_demo.py").read_text(encoding="utf-8")
        self.assertEqual(http.count('"version":"1.1.18"'), 2)
        self.assertIn('Route("/garmin/ingress/release-gate", public_release_gate_status)', http)
        self.assertIn('def get_garmin_release_security_gate(ctx: Context)', mcp)
        self.assertIn("middleware=[Middleware(GarminPushLockdown)]", http)
        self.assertIn("async def lifespan(_app):\n    require_release_gate_pass()", http)
        for suffix in ("activities", "activity-details", "activity-files",
                       "manually-updated", "moveiq", "deregistrations", "permissions-change"):
            self.assertIn(f'Route("/garmin/push/{suffix}", garmin_push_disabled', http)


if __name__ == "__main__":
    unittest.main()
