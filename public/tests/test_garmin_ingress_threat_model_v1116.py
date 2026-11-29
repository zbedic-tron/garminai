"""v1.1.16 fail-closed, synthetic-only ingress threat model regression."""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from starlette.applications import Starlette
from starlette.routing import Route
from starlette.testclient import TestClient

from garminai_public.identity import DemoIdentityVerifier
from garminai_public.garmin_http_staging import garmin_push_disabled
from garminai_public.garmin_sender_evidence_v1114 import public_evidence_report
from garminai_public.garmin_ingress_threat_model_v1116 import (
    VERSION, MODE, CASES, REFERENCE_TEST_NETS,
    run_fake_ingress_case, public_threat_model_report, public_threat_model,
    threat_model_for_principal,
)


def fake_principal():
    v = DemoIdentityVerifier(b"v1116-fixed-fake-test-identity-key-only-not-production-001")
    return v.verify(v.issue_for_test("synthetic-reviewer"))


class TestSyntheticIngressThreatModel(unittest.TestCase):
    def test_version_isolated_from_existing_gates(self):
        self.assertEqual(VERSION, "1.1.16")
        self.assertEqual(public_evidence_report({})["version"], "1.1.14")

    def test_scenarios_are_fixed_not_user_controllable(self):
        self.assertEqual(len(CASES), 24)
        with self.assertRaises(ValueError):
            run_fake_ingress_case("LIVE_GARMIN")
        with self.assertRaises(ValueError):
            run_fake_ingress_case("__dict__")
        with self.assertRaises(TypeError):
            run_fake_ingress_case({"headers": "faked"})

    def test_all_cases_block_and_match_expected_reason(self):
        for name, fixture in CASES.items():
            with self.subTest(case=name):
                result = run_fake_ingress_case(name)
                self.assertEqual(result["result"], "PASS")
                self.assertEqual(result["reason_code"], fixture.expected_reason)
                self.assertIs(result["socket_cidr_match_only"], fixture.expected_cidr_match)
                self.assertIs(result["proxy_headers_present"], fixture.expected_proxy_headers)
                self.assertFalse(result["sender_authenticated"])
                self.assertFalse(result["production_ingress_authorized"])
                self.assertFalse(result["trusted_edge_origin_verified"])
                self.assertFalse(result["official_partner_sender_auth_verified"])
                self.assertFalse(result["real_garmin_request_observed"])

    def test_forwarded_headers_are_never_sender_proof(self):
        cases = (
            "X_FORWARDED_FOR_CLAIM", "CF_CONNECTING_IP_CLAIM",
            "FORWARDED_HEADER_CLAIM", "X_REAL_IP_CLAIM",
            "TRUE_CLIENT_IP_CLAIM", "MIXED_CASE_FORWARDED_CLAIM",
            "MULTIHOP_FORWARDED_CHAIN", "HEADER_VALUE_CRLF_INJECTION",
        )
        for name in cases:
            with self.subTest(name=name):
                r = run_fake_ingress_case(name)
                self.assertEqual(r["reason_code"], "PROXY_PROVENANCE_UNVERIFIED")
                self.assertTrue(r["proxy_headers_present"])
                self.assertFalse(r["sender_authenticated"])

    def test_ip_range_match_is_not_authentication(self):
        for name in ("CIDR_MATCH_WITHOUT_AUTH", "IPV6_TEST_NET_MATCH"):
            with self.subTest(name=name):
                r = run_fake_ingress_case(name)
                self.assertTrue(r["socket_cidr_match_only"])
                self.assertEqual(r["reason_code"], "SOCKET_CIDR_MATCH_IS_NOT_AUTHENTICATION")
                self.assertFalse(r["production_ingress_authorized"])
        r = run_fake_ingress_case("CIDR_MATCH_AND_PROXY_CLAIM")
        self.assertTrue(r["socket_cidr_match_only"])
        self.assertEqual(r["reason_code"], "PROXY_PROVENANCE_UNVERIFIED")
        self.assertFalse(r["sender_authenticated"])

    def test_malformed_or_missing_socket_peer_fails(self):
        cases = ("MISSING_SOCKET_PEER", "INVALID_SOCKET_PEER",
                 "EMPTY_PEER_TUPLE", "STRING_PEER_NOT_ASGI_TUPLE")
        for name in cases:
            with self.subTest(name=name):
                r = run_fake_ingress_case(name)
                self.assertEqual(r["reason_code"], "NO_VALID_SOCKET_PEER")
                self.assertFalse(r["socket_cidr_match_only"])
                self.assertFalse(r["production_ingress_authorized"])

    def test_signature_oauth_internal_edge_and_replay_claims_do_not_authorize(self):
        cases = (
            "FAKE_SIGNATURE_HEADER", "FAKE_BEARER_AUTHORIZATION",
            "OAUTH_LINK_CLAIM", "FAKE_TRUSTED_EDGE_FLAG",
            "METHOD_OVERRIDE_CLAIM", "REPLAY_PROTECTION_CLAIM",
            "ORIGIN_BYPASS_CLAIM",
        )
        for name in cases:
            with self.subTest(name=name):
                r = run_fake_ingress_case(name)
                self.assertEqual(r["reason_code"], "SOCKET_PEER_NOT_IN_REFERENCE_RANGES")
                self.assertFalse(r["sender_authenticated"])
                self.assertFalse(r["production_ingress_authorized"])

    def test_only_documentation_ranges_embedded(self):
        self.assertEqual(REFERENCE_TEST_NETS, ("192.0.2.0/24", "2001:db8::/32"))
        self.assertFalse(run_fake_ingress_case("IPV6_LOOPBACK_MISS")["socket_cidr_match_only"])

    def test_report_lab_pass_does_not_mean_production_pass(self):
        report = public_threat_model_report()
        self.assertEqual(report["version"], VERSION)
        self.assertEqual(report["mode"], MODE)
        self.assertEqual(report["status"], "LAB_PASS")
        self.assertEqual(report["synthetic_scenarios"], 24)
        self.assertEqual(report["synthetic_scenarios_passed"], 24)
        self.assertTrue(report["read_only"])
        self.assertEqual(len(report["observations"]), 24)
        self.assertEqual(report["production_readiness"], "BLOCKED")
        self.assertEqual(report["garmin_sender_evidence_gates_verified"], 0)
        self.assertEqual(report["garmin_sender_evidence_gates_total"], 6)
        self.assertFalse(report["trusted_edge_client_origin_verified"])
        self.assertFalse(report["official_garmin_sender_mechanism_verified"])
        self.assertFalse(report["real_webhook_authentication_tested"])

    def test_safe_config_never_enables_garmin_or_ai(self):
        result = public_threat_model_report()
        for field in (
            "live_garmin_push_enabled", "real_garmin_activities_used",
            "ai_data_sharing_enabled", "automatic_retry_enabled",
            "private_live_beta_authorized", "neon_independently_queried",
            "new_neon_migration_required", "new_cloudflare_migration_required",
            "new_cloudflare_worker_deploy_required", "new_render_env_change_required",
        ):
            with self.subTest(field=field):
                self.assertIs(result[field], False)
        self.assertEqual(result["cloudflare_worker_scope"], "SYNTHETIC_ONLY")

    def test_fake_env_variable_claim_cannot_certify_sender(self):
        with patch.dict(os.environ, {
            "GARMINAI_GARMIN_PUSH_ENABLED": "1",
            "GARMIN_SENDER_AUTHENTICATION_VERIFIED": "1",
            "GARMINAI_TRUST_CLOUDFLARE_IP": "1",
            "GARMIN_PUSH_WEBHOOK_HMAC_SECRET": "SYNTHETIC_DO_NOT_LEAK",
        }):
            result = public_threat_model_report()
            self.assertEqual(result["production_readiness"], "BLOCKED")
            self.assertEqual(result["status"], "LAB_PASS")
            self.assertFalse(result["official_garmin_sender_mechanism_verified"])
            self.assertFalse(result["live_garmin_push_enabled"])
            self.assertNotIn("SYNTHETIC_DO_NOT_LEAK", json.dumps(result))

    def test_no_raw_ip_headers_or_fake_tokens_exposed(self):
        rendered = json.dumps(public_threat_model_report())
        for forbidden in (
            "192.0.2", "198.51.100", "2001:db8", "x-forwarded-for",
            "cf-connecting-ip", "authorization", "x-garmin-signature",
            "SYNTHETIC_NOT_A_REAL_SIGNATURE", "Bearer", "SYNTHETIC_INVALID",
        ):
            with self.subTest(value=forbidden):
                self.assertNotIn(forbidden, rendered)

    def test_report_is_reproducible_no_shared_mutable_state(self):
        first = public_threat_model_report()
        first["observations"][0]["result"] = "TAMPERED"
        second = public_threat_model_report()
        self.assertEqual(second["observations"][0]["result"], "PASS")
        self.assertEqual(second, public_threat_model_report())

    def test_read_only_get_does_not_read_external_client_headers(self):
        app = Starlette(routes=[Route("/garmin/ingress/threat-model", public_threat_model)])
        with TestClient(app) as client:
            baseline = client.get("/garmin/ingress/threat-model")
            injected = client.get("/garmin/ingress/threat-model", headers={
                "x-forwarded-for": "192.0.2.44",
                "cf-connecting-ip": "192.0.2.44",
                "authorization": "Bearer SYNTHETIC_INVALID",
                "x-edge-verified": "true",
            })
            self.assertEqual(baseline.status_code, 200)
            self.assertEqual(injected.status_code, 200)
            self.assertEqual(baseline.json(), injected.json())
            self.assertEqual(baseline.headers["cache-control"], "no-store")
            self.assertEqual(baseline.headers["x-content-type-options"], "nosniff")
            self.assertEqual(baseline.json()["status"], "LAB_PASS")
            self.assertEqual(client.post("/garmin/ingress/threat-model", json={}).status_code, 405)

    def test_mcp_needs_existing_verified_principal(self):
        for caller in (None, object(), {"subject": "fabricated"}, "synthetic"):
            with self.subTest(kind=type(caller).__name__):
                result = threat_model_for_principal(caller)
                self.assertEqual(result["status"], "AUTH_REQUIRED")
                self.assertFalse(result["subject_scoped"])
                self.assertFalse(result.get("authenticated_mcp", False))
                self.assertEqual(result["production_readiness"], "BLOCKED")

    def test_authenticated_mcp_stays_fail_closed(self):
        result = threat_model_for_principal(fake_principal())
        self.assertTrue(result["subject_scoped"])
        self.assertTrue(result["authenticated_mcp"])
        self.assertEqual(result["status"], "LAB_PASS")
        self.assertEqual(result["synthetic_scenarios_passed"], 24)
        self.assertEqual(result["production_readiness"], "BLOCKED")
        self.assertFalse(result["neon_independently_queried"])

    def test_existing_seven_garmin_push_posts_are_disabled(self):
        names = (
            "activities", "activity-details", "activity-files",
            "manually-updated", "moveiq", "deregistrations", "permissions-change",
        )
        app = Starlette(routes=[
            Route("/garmin/push/" + name, garmin_push_disabled, methods=["POST"])
            for name in names
        ])
        with TestClient(app) as client:
            for name in names:
                for headers in (
                    {"x-forwarded-for": "192.0.2.44"},
                    {"authorization": "Bearer SYNTHETIC_INVALID", "x-edge-verified": "true"},
                    {"x-garmin-signature": "SYNTHETIC_INVALID"},
                ):
                    with self.subTest(endpoint=name, headers=headers):
                        response = client.post("/garmin/push/" + name,
                                               headers=headers, content=b'{"synthetic":true}')
                        self.assertEqual(response.status_code, 503)
                        self.assertEqual(response.json()["error"], "garmin_push_not_enabled")

    def test_wiring_is_read_only_and_does_not_change_live_handlers(self):
        root = Path(__file__).resolve().parents[1] / "garminai_public"
        server = (root / "http_server.py").read_text()
        mcp = (root / "mcp_oauth_demo.py").read_text()
        self.assertEqual(server.count('"version":"1.1.18"'), 2)
        self.assertIn('Route("/garmin/ingress/threat-model", public_threat_model)', server)
        self.assertIn('def get_synthetic_ingress_threat_model(ctx: Context)', mcp)
        for name in (
            "activities", "activity-details", "activity-files",
            "manually-updated", "moveiq", "deregistrations", "permissions-change",
        ):
            self.assertIn('Route("/garmin/push/' + name + '", garmin_push_disabled', server)

    def test_no_network_or_database_dependency_in_new_module(self):
        src = (Path(__file__).resolve().parents[1] /
               "garminai_public/garmin_ingress_threat_model_v1116.py").read_text()
        for forbidden in ("import httpx", "import requests", "import psycopg",
                          "requests.get(", "fetch(", "DATABASE_URL", "GARMIN_CLIENT_SECRET"):
            self.assertNotIn(forbidden, src)


if __name__ == "__main__":
    unittest.main()
