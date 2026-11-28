"""v1.1.15 deterministic, offline-only durable ACK preconditions tests."""
import json
from pathlib import Path
import unittest

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_http_staging import garmin_push_disabled
from garminai_public.garmin_ack_lab_v1115 import (
    VERSION, MODE, EXPECTED, LAB_CUTOFF_TICKS, MockD1,
    _digest, run_synthetic_ack_case, public_ack_lab_report,
    public_ack_lab, ack_lab_for_principal,
)


def fake_principal():
    v = DemoIdentityVerifier(b"v1115-a-fake-test-secret-not-for-Garmin-prod-001")
    return v.verify(v.issue_for_test("synthetic-test-only"))


class TestOfflineAckLab(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "1.1.15")

    def test_all_lab_scenarios_match_expectations(self):
        for scenario, expected in EXPECTED.items():
            with self.subTest(scenario=scenario):
                out = run_synthetic_ack_case(scenario)
                self.assertEqual(out["http_candidate"], expected)
                self.assertEqual(out["ack_candidate"], expected == 200)
                self.assertFalse(out["production_ack_authorized"])

    def test_no_garmin_sla_claims(self):
        for scenario in EXPECTED:
            with self.subTest(scenario=scenario):
                result = run_synthetic_ack_case(scenario)
                self.assertEqual(result["clock_basis"], "SYNTHETIC_LOGICAL_TICKS_NOT_GARMIN_SLA")
                self.assertEqual(result["lab_cutoff_ticks"], LAB_CUTOFF_TICKS)

    def test_nominal_requires_confirmed_commit_and_readback(self):
        out = run_synthetic_ack_case("NOMINAL")
        self.assertTrue(out["ack_candidate"])
        self.assertTrue(out["commit_record_present"])
        self.assertTrue(out["readback_matched"])
        self.assertFalse(out["duplicate"])
        self.assertLessEqual(out["elapsed_lab_ticks"], LAB_CUTOFF_TICKS)

    def test_duplicate_same_digest_idempotent(self):
        out = run_synthetic_ack_case("DUPLICATE")
        self.assertEqual(out["http_candidate"], 200)
        self.assertTrue(out["duplicate"])
        self.assertTrue(out["readback_matched"])

    def test_conflicting_digest_must_not_ack(self):
        out = run_synthetic_ack_case("CONFLICTING_DIGEST")
        self.assertEqual(out["http_candidate"], 409)
        self.assertFalse(out["ack_candidate"])

    def test_mock_d1_conflict_does_not_overwrite(self):
        d = MockD1()
        old = _digest("SYNTHETIC_OLD")
        new = _digest("SYNTHETIC_NEW")
        d.stage("SYNTHETIC_X", old)
        self.assertEqual(d.commit(), "INSERTED")
        d.stage("SYNTHETIC_X", new)
        self.assertEqual(d.commit(), "CONFLICT")
        self.assertEqual(d.readback("SYNTHETIC_X"), old)

    def test_mock_d1_rollback_discards_pending(self):
        d = MockD1()
        d.stage("SYNTHETIC_X", _digest("SYNTHETIC"))
        d.rollback()
        self.assertIsNone(d.readback("SYNTHETIC_X"))
        self.assertIsNone(d.staged)

    def test_mock_d1_commit_failure_does_not_write(self):
        d = MockD1()
        d.stage("SYNTHETIC_X", _digest("SYNTHETIC"))
        self.assertEqual(d.commit(succeed=False), "FAILED")
        self.assertEqual(d.committed, {})

    def test_reject_preconditions_before_storage(self):
        for case in ("SOURCE_UNVERIFIED", "OWNER_UNVERIFIED", "PAYLOAD_INVALID", "MALFORMED_ID"):
            with self.subTest(case=case):
                r = run_synthetic_ack_case(case)
                self.assertFalse(r["commit_record_present"])
                self.assertFalse(r["ack_candidate"])

    def test_rollback_or_failed_commit_never_acks(self):
        for case in ("ROLLBACK", "COMMIT_FAILED", "TIMEOUT_BEFORE_COMMIT"):
            with self.subTest(case=case):
                r = run_synthetic_ack_case(case)
                self.assertFalse(r["commit_record_present"])
                self.assertFalse(r["ack_candidate"])

    def test_missing_or_wrong_readback_never_acks(self):
        for case in ("READBACK_MISSING", "READBACK_MISMATCH"):
            with self.subTest(case=case):
                r = run_synthetic_ack_case(case)
                self.assertTrue(r["commit_record_present"])
                self.assertFalse(r["readback_matched"])
                self.assertFalse(r["ack_candidate"])

    def test_commit_alone_cannot_ack_after_cutoff(self):
        for case in ("SLOW_READBACK", "TIMEOUT_AFTER_COMMIT"):
            with self.subTest(case=case):
                r = run_synthetic_ack_case(case)
                self.assertTrue(r["commit_record_present"])
                self.assertTrue(r["readback_matched"])
                self.assertGreater(r["elapsed_lab_ticks"], LAB_CUTOFF_TICKS)
                self.assertFalse(r["ack_candidate"])

    def test_unknown_scenario_rejected(self):
        with self.assertRaises(ValueError):
            run_synthetic_ack_case("LIVE_GARMIN")

    def test_public_report_static_and_fail_closed(self):
        r = public_ack_lab_report()
        self.assertEqual(r["status"], "LAB_PASS")
        self.assertEqual(r["synthetic_scenarios"], len(EXPECTED))
        self.assertEqual(r["synthetic_scenarios_passed"], len(EXPECTED))
        self.assertEqual(r["mode"], MODE)
        self.assertFalse(r["durable_live_ack_validated"])
        self.assertFalse(r["official_garmin_ack_deadline_verified"])
        self.assertFalse(r["official_garmin_sender_mechanism_verified"])
        self.assertEqual(r["production_readiness"], "BLOCKED")
        self.assertEqual(r["sender_evidence_gates_verified"], 0)
        self.assertFalse(r["real_garmin_activities_used"])
        self.assertFalse(r["ai_data_sharing_enabled"])
        self.assertFalse(r["automatic_retry_enabled"])
        self.assertFalse(r["live_garmin_push_enabled"])
        self.assertFalse(r["new_neon_migration_required"])
        self.assertFalse(r["new_cloudflare_worker_deploy_required"])

    def test_no_sensitive_inputs_or_user_data(self):
        r = json.dumps(public_ack_lab_report())
        for forbidden in ("DATABASE_URL", "GARMIN_CLIENT_SECRET", "Bearer ", "garmin_user_id", "203.0.113."):
            self.assertNotIn(forbidden, r)

    def test_no_mcp_access_without_verified_principal(self):
        for caller in (None, object(), {"subject": "spoof"}, "synthetic-test-only"):
            with self.subTest(kind=type(caller).__name__):
                r = ack_lab_for_principal(caller)
                self.assertEqual(r["status"], "AUTH_REQUIRED")
                self.assertFalse(r["subject_scoped"])

    def test_mcp_verified_principal_still_blocks_production(self):
        r = ack_lab_for_principal(fake_principal())
        self.assertTrue(r["authenticated_mcp"])
        self.assertTrue(r["subject_scoped"])
        self.assertEqual(r["status"], "LAB_PASS")
        self.assertEqual(r["production_readiness"], "BLOCKED")
        self.assertFalse(r["neon_independently_queried"])

    def test_get_only_route(self):
        app = Starlette(routes=[Route("/garmin/ingress/ack-lab", public_ack_lab)])
        with TestClient(app) as c:
            get = c.get("/garmin/ingress/ack-lab")
            self.assertEqual(get.status_code, 200)
            self.assertEqual(get.headers["cache-control"], "no-store")
            self.assertEqual(get.headers["x-content-type-options"], "nosniff")
            self.assertEqual(get.json()["status"], "LAB_PASS")
            self.assertEqual(c.post("/garmin/ingress/ack-lab", json={}).status_code, 405)

    def test_existing_push_endpoints_still_return_503(self):
        names = ("activities", "activity-details", "activity-files", "manually-updated",
                 "moveiq", "deregistrations", "permissions-change")
        app = Starlette(routes=[
            Route("/garmin/push/" + n, garmin_push_disabled, methods=["POST"]) for n in names
        ])
        with TestClient(app) as c:
            for name in names:
                with self.subTest(name=name):
                    r = c.post("/garmin/push/" + name, json={"kind": "SYNTHETIC"})
                    self.assertEqual(r.status_code, 503)
                    self.assertEqual(r.json()["error"], "garmin_push_not_enabled")

    def test_server_and_19th_mcp_tool_registered(self):
        root = Path(__file__).resolve().parents[1]
        server = (root / "garminai_public/http_server.py").read_text()
        mcp = (root / "garminai_public/mcp_oauth_demo.py").read_text()
        self.assertIn('Route("/garmin/ingress/ack-lab", public_ack_lab)', server)
        self.assertIn('def get_synthetic_ack_preconditions_lab(ctx: Context)', mcp)
        self.assertEqual(server.count('"version":"1.1.16"'), 2)
        for n in ("activities", "activity-details", "activity-files", "manually-updated",
                  "moveiq", "deregistrations", "permissions-change"):
            self.assertIn('Route("/garmin/push/' + n + '", garmin_push_disabled', server)


if __name__ == "__main__":
    unittest.main()
