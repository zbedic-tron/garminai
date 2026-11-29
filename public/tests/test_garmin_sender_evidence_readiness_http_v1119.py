"""v1.1.19 read-only HTTP/MCP wiring, fail-closed authentication fixtures."""
import unittest
from pathlib import Path

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_sender_evidence_readiness_http_v1119 import (
    public_evidence_readiness_status, evidence_readiness_for_principal,
)


def verified():
    verifier = DemoIdentityVerifier(b"v1119-fixture-only-verified-subject-secret-123456789")
    return verifier.verify(verifier.issue_for_test("fictional-v1119-reviewer"))


class EvidenceReadinessHTTPTests(unittest.TestCase):
    def test_get_only_returns_redacted_report_no_cache(self):
        app = Starlette(routes=[Route("/garmin/ingress/evidence-readiness", public_evidence_readiness_status)])
        with TestClient(app) as c:
            response = c.get("/garmin/ingress/evidence-readiness")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["cache-control"], "no-store")
            self.assertEqual(response.headers["x-content-type-options"], "nosniff")
            r = response.json()
            self.assertEqual(r["version"], "1.1.19")
            self.assertEqual(r["status"], "REVIEW_REQUIRED")
            self.assertEqual(r["preflight_status"], "POLICY_PREFLIGHT_PASS")
            self.assertEqual(r["evidence_gates_verified"], 0)
            self.assertEqual(len(r["review_queue"]), 6)
            self.assertNotIn("authenticated_mcp", r)
            self.assertNotIn("subject_scoped", r)
            self.assertEqual(c.post("/garmin/ingress/evidence-readiness").status_code, 405)
            self.assertEqual(c.put("/garmin/ingress/evidence-readiness").status_code, 405)

    def test_spoofed_headers_and_query_data_cannot_change_readiness(self):
        app = Starlette(routes=[Route("/garmin/ingress/evidence-readiness", public_evidence_readiness_status)])
        with TestClient(app) as c:
            baseline = c.get("/garmin/ingress/evidence-readiness").json()
            spoofed = c.get("/garmin/ingress/evidence-readiness?verified=true&production=READY", headers={
                "Authorization": "Bearer FAKE_CREDENTIAL", "X-Garmin-Signature": "FAKE_SIGNATURE",
                "X-Forwarded-For": "203.0.113.42", "CF-Connecting-IP": "203.0.113.43",
            })
            self.assertEqual(spoofed.json(), baseline)
            self.assertNotIn("FAKE_CREDENTIAL", spoofed.text)
            self.assertNotIn("FAKE_SIGNATURE", spoofed.text)
            self.assertNotIn("203.0.113", spoofed.text)
            self.assertEqual(spoofed.json()["production_readiness"], "BLOCKED")

    def test_non_verified_mcp_principals_are_rejected(self):
        for fake in (None, object(), {"sub": "fake"}, "fake", True):
            with self.subTest(fake=type(fake).__name__):
                r = evidence_readiness_for_principal(fake)
                self.assertEqual(r["status"], "AUTH_REQUIRED")
                self.assertFalse(r["subject_scoped"])
                self.assertFalse(r["authenticated_mcp"])
                self.assertEqual(r["evidence_gates_verified"], 0)
                self.assertEqual(r["production_readiness"], "BLOCKED")
                self.assertNotIn("review_queue", r)

    def test_verified_mcp_has_checklist_but_no_authorization(self):
        r = evidence_readiness_for_principal(verified())
        self.assertTrue(r["authenticated_mcp"])
        self.assertTrue(r["subject_scoped"])
        self.assertEqual(r["status"], "REVIEW_REQUIRED")
        self.assertEqual(r["preflight_status"], "POLICY_PREFLIGHT_PASS")
        self.assertEqual(r["evidence_gates_verified"], 0)
        self.assertEqual(r["production_readiness"], "BLOCKED")
        self.assertFalse(r["garmin_sender_authenticated"])
        self.assertFalse(r["live_garmin_push_enabled"])
        self.assertFalse(r["neon_independently_queried"])
        self.assertTrue(r["garmin_endpoint_configuration_should_remain_disabled"])

    def test_wiring_to_new_http_and_23rd_mcp_tool(self):
        root = Path(__file__).resolve().parents[1]
        http = (root / "garminai_public/http_server.py").read_text(encoding="utf-8")
        mcp = (root / "garminai_public/mcp_oauth_demo.py").read_text(encoding="utf-8")
        self.assertEqual(http.count('"version":"1.1.19"'), 2)
        self.assertIn('Route("/garmin/ingress/evidence-readiness", public_evidence_readiness_status)', http)
        self.assertIn('def get_garmin_sender_evidence_readiness(ctx: Context)', mcp)
        self.assertIn('return evidence_readiness_from_context(ctx)', mcp)
        self.assertIn('middleware=[Middleware(GarminPushLockdown)]', http)
        self.assertIn('require_release_gate_pass()', http)
        for suffix in ("activities", "activity-details", "activity-files", "manually-updated",
                       "moveiq", "deregistrations", "permissions-change"):
            self.assertIn(f'Route("/garmin/push/{suffix}", garmin_push_disabled', http)


if __name__ == "__main__":
    unittest.main()
