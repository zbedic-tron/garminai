"""v1.1.20 pure synthetic offline consistency tests, no external connections."""
import copy
import unittest
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.routing import Route

from garminai_public.garmin_cross_layer_audit_v1120 import (
    VERSION, inspect_cross_layer_snapshots,
)
from garminai_public.garmin_http_staging import garmin_push_disabled
from garminai_public.garmin_production_lock_v1117 import (
    GarminPushLockdown, PUSH_PATHS, lockdown_snapshot,
)
from garminai_public.garmin_release_gate_http_v1118 import public_release_gate_report
from garminai_public.garmin_sender_evidence_readiness_v1119 import public_evidence_readiness_report


def baseline():
    fake_app = Starlette(
        routes=[Route(path, garmin_push_disabled, methods=["POST"]) for path in sorted(PUSH_PATHS)],
        middleware=[Middleware(GarminPushLockdown)],
    )
    return {
        "lockdown": lockdown_snapshot(fake_app),
        "release_gate": public_release_gate_report(),
        "evidence_readiness": public_evidence_readiness_report(),
    }


class CrossLayerPureAudit(unittest.TestCase):
    def test_real_local_static_and_synthetic_in_process_baseline(self):
        r = inspect_cross_layer_snapshots(baseline())
        self.assertEqual(VERSION, "1.1.20")
        self.assertEqual(r["status"], "CROSS_LAYER_CONSISTENT", r["error_codes"])
        self.assertTrue(r["cross_layer_consistency_passed"])
        self.assertEqual(r["error_codes"], [])
        self.assertTrue(all(r["layer_checks"].values()))
        self.assertEqual(r["checked_layers"], 3)
        self.assertEqual(r["expected_existing_push_routes"], 7)
        self.assertEqual(r["evidence_gates_verified"], 0)
        self.assertEqual(r["evidence_gates_total"], 6)
        self.assertEqual(r["production_readiness"], "BLOCKED")
        self.assertFalse(r["real_http_requests_tested"])
        self.assertFalse(r["garmin_sender_authenticated"])

    def test_negative_fixtures_reject_mutations_and_withhold_authorization(self):
        original = baseline()
        cases = [
            ("missing-layer", lambda v: v.pop("lockdown"), "LAYER_SET_DRIFT"),
            ("added-layer", lambda v: v.update({"rogue": {}}), "LAYER_SET_DRIFT"),
            ("malformed-layer", lambda v: v.update({"lockdown": "spoof"}), "LAYER_REPORT_MISSING_OR_INVALID"),
            ("wrong-lockdown-version", lambda v: v["lockdown"].update(version="1.1.20"), "LAYER_VERSION_DRIFT"),
            ("wrong-gate-version", lambda v: v["release_gate"].update(version="1.1.20"), "LAYER_VERSION_DRIFT"),
            ("wrong-evidence-version", lambda v: v["evidence_readiness"].update(version="1.1.20"), "LAYER_VERSION_DRIFT"),
            ("no-middleware", lambda v: v["lockdown"].update(asgi_lockdown_middleware_installed=False), "LOCKDOWN_INVARIANT_DRIFT"),
            ("route-count-drift", lambda v: v["lockdown"].update(expected_existing_push_routes=8), "LOCKDOWN_INVARIANT_DRIFT"),
            ("new-push-route", lambda v: v["lockdown"].update(unexpected_push_route_present=True), "LOCKDOWN_INVARIANT_DRIFT"),
            ("unprotected-handler", lambda v: v["lockdown"].update(existing_push_routes_unchanged=False), "LOCKDOWN_INVARIANT_DRIFT"),
            ("lockdown-claimed-pass", lambda v: v["lockdown"].update(all_route_checks_passed="true"), "LOCKDOWN_INVARIANT_DRIFT"),
            ("static-fail", lambda v: v["release_gate"].update(status="STATIC_GATE_FAILED"), "RELEASE_POLICY_DRIFT"),
            ("static-errors", lambda v: v["release_gate"].update(error_codes=["SYNTHETIC"]), "RELEASE_POLICY_DRIFT"),
            ("static-truthy-approval", lambda v: v["release_gate"].update(release_candidate_meets_static_policy=1), "RELEASE_POLICY_DRIFT"),
            ("schema-fail", lambda v: v["evidence_readiness"].update(preflight_status="POLICY_PREFLIGHT_FAILED"), "EVIDENCE_PREFLIGHT_DRIFT"),
            ("fake-verified", lambda v: v["evidence_readiness"].update(evidence_gates_verified=6), "EVIDENCE_PREFLIGHT_DRIFT"),
            ("fake-sender-auth", lambda v: v["evidence_readiness"].update(garmin_sender_authenticated=True), "CROSS_LAYER_SAFETY_STATE_DRIFT"),
            ("fake-trusted-proxy", lambda v: v["lockdown"].update(trusted_proxy_origin_verified=True), "CROSS_LAYER_SAFETY_STATE_DRIFT"),
            ("fake-production", lambda v: v["release_gate"].update(production_readiness="READY"), "CROSS_LAYER_SAFETY_STATE_DRIFT"),
            ("enable-push", lambda v: v["lockdown"].update(live_garmin_push_enabled=True), "CROSS_LAYER_SAFETY_STATE_DRIFT"),
            ("fake-false-string", lambda v: v["release_gate"].update(ai_data_sharing_enabled="false"), "CROSS_LAYER_SAFETY_STATE_DRIFT"),
            ("replay-enabled", lambda v: v["evidence_readiness"].update(automatic_retry_enabled=True), "CROSS_LAYER_SAFETY_STATE_DRIFT"),
            ("fake-approval-in-queue", lambda v: v["evidence_readiness"]["review_queue"][0].update(verification="VERIFIED"), "EVIDENCE_REVIEW_QUEUE_DRIFT"),
            ("modified-evidence", lambda v: v["evidence_readiness"]["review_queue"][2].update(required_evidence="ANY_DOCUMENT"), "EVIDENCE_REVIEW_QUEUE_DRIFT"),
            ("duplicate-gate", lambda v: v["evidence_readiness"]["review_queue"].__setitem__(2, v["evidence_readiness"]["review_queue"][1]), "EVIDENCE_REVIEW_QUEUE_DRIFT"),
            ("remove-review", lambda v: v["evidence_readiness"].pop("review_queue"), "EVIDENCE_REVIEW_QUEUE_DRIFT"),
            ("add-review", lambda v: v["evidence_readiness"]["review_queue"].append({"gate": "INVENTED", "verification": "PENDING"}), "EVIDENCE_REVIEW_QUEUE_DRIFT"),
            ("fake-documents", lambda v: v["evidence_readiness"].update(partner_documents_ingested=True), "EVIDENCE_PREFLIGHT_DRIFT"),
            ("source-missing", lambda v: v["release_gate"].update(error_codes=["CHECKOUT_SOURCES_UNAVAILABLE"]), "RELEASE_POLICY_DRIFT"),
            ("activity-access", lambda v: v["lockdown"].update(real_garmin_activities_used=True), "CROSS_LAYER_SAFETY_STATE_DRIFT"),
        ]
        for label, mutate, expected in cases:
            with self.subTest(scenario=label):
                value = copy.deepcopy(original)
                mutate(value)
                r = inspect_cross_layer_snapshots(value)
                self.assertEqual(r["status"], "CROSS_LAYER_DRIFT_REVIEW_REQUIRED", label)
                self.assertFalse(r["cross_layer_consistency_passed"])
                self.assertIn(expected, r["error_codes"], label)
                self.assertFalse(r["layer_checks"]["evidence_readiness"] if label in {"fake-approval-in-queue", "modified-evidence", "duplicate-gate", "remove-review", "add-review"} else r["cross_layer_consistency_passed"])
                self.assertEqual(r["production_readiness"], "BLOCKED")
                self.assertFalse(r["live_garmin_push_enabled"])
                self.assertEqual(r["evidence_gates_verified"], 0)

    def test_invalid_non_mapping_shapes_fail_without_echoing(self):
        for bad in (None, "TOP_SECRET", b"SENSITIVE", 123, [], True):
            with self.subTest(type=type(bad).__name__):
                r = inspect_cross_layer_snapshots(bad)
                self.assertFalse(r["cross_layer_consistency_passed"])
                self.assertNotIn("TOP_SECRET", str(r))
                self.assertNotIn("SENSITIVE", str(r))
                self.assertEqual(r["production_readiness"], "BLOCKED")

    def test_missing_safety_field_fails_closed(self):
        for name, field in (("lockdown", "garmin_sender_authenticated"),
                            ("release_gate", "read_only"),
                            ("evidence_readiness", "evidence_gates_total")):
            with self.subTest(layer=name, field=field):
                value = baseline()
                value[name].pop(field)
                r = inspect_cross_layer_snapshots(value)
                self.assertFalse(r["cross_layer_consistency_passed"])
                self.assertNotEqual(r["error_codes"], [])

    def test_fixed_paths_and_code_registration_are_present(self):
        root = Path(__file__).resolve().parents[1]
        http = (root / "garminai_public/http_server.py").read_text(encoding="utf-8")
        mcp = (root / "garminai_public/mcp_oauth_demo.py").read_text(encoding="utf-8")
        self.assertEqual(http.count('"version":"1.1.20"'), 2)
        self.assertIn('Route("/garmin/ingress/cross-layer-audit", public_cross_layer_audit_status)', http)
        self.assertIn('def get_garmin_cross_layer_safety_audit(ctx: Context)', mcp)
        self.assertIn('return cross_layer_audit_from_context(ctx)', mcp)
        self.assertIn('Middleware(GarminPushLockdown)', http)
        self.assertIn('require_release_gate_pass()', http)
        self.assertEqual(sum('Route("/garmin/push/'+path.rsplit('/',1)[-1]+'", garmin_push_disabled' in http
                             for path in PUSH_PATHS), 7)


if __name__ == "__main__":
    unittest.main()
