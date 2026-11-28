"""v1.1.16: deterministic, OFFLINE-ONLY trusted-ingress threat-model laboratory.

No real requests are inspected. All ASGI scopes and headers below are fixed,
fictional test fixtures. A test-net CIDR match, OAuth link, pseudo-signature,
forwarded header or invented trusted-edge claim is NEVER Garmin authentication.
No Garmin sender protocol is assumed and no live POST can be authorized.
"""
from __future__ import annotations

from dataclasses import dataclass

from starlette.responses import JSONResponse

from .identity import VerifiedPrincipal
from .garmin_sender_trust_v1113 import EVIDENCE_GATES, offline_source_claim_probe

VERSION = "1.1.16"
MODE = "OFFLINE_TRUSTED_INGRESS_THREAT_MODEL"
REFERENCE_TEST_NETS = ("192.0.2.0/24", "2001:db8::/32")  # RFC documentation networks ONLY


@dataclass(frozen=True)
class FakeCase:
    peer: object
    headers: tuple[tuple[bytes, bytes], ...]
    expected_reason: str
    expected_cidr_match: bool = False
    expected_proxy_headers: bool = False


NO_MATCH = "SOCKET_PEER_NOT_IN_REFERENCE_RANGES"
MATCH_NOT_AUTH = "SOCKET_CIDR_MATCH_IS_NOT_AUTHENTICATION"
PROXY_UNKNOWN = "PROXY_PROVENANCE_UNVERIFIED"
INVALID_PEER = "NO_VALID_SOCKET_PEER"

# These are invented inputs. DO NOT import actual Garmin partner IP ranges,
# private network telemetry or live request headers into this module.
CASES: dict[str, FakeCase] = {
    "PLAIN_DOCUMENTATION_PEER": FakeCase(("198.51.100.22", 1234), (), NO_MATCH),
    "X_FORWARDED_FOR_CLAIM": FakeCase(("198.51.100.22", 1234),
                                       ((b"x-forwarded-for", b"192.0.2.55"),),
                                       PROXY_UNKNOWN, expected_proxy_headers=True),
    "CF_CONNECTING_IP_CLAIM": FakeCase(("198.51.100.22", 1234),
                                        ((b"cf-connecting-ip", b"192.0.2.55"),),
                                        PROXY_UNKNOWN, expected_proxy_headers=True),
    "FORWARDED_HEADER_CLAIM": FakeCase(("198.51.100.22", 1234),
                                        ((b"forwarded", b"for=192.0.2.55;proto=https"),),
                                        PROXY_UNKNOWN, expected_proxy_headers=True),
    "X_REAL_IP_CLAIM": FakeCase(("198.51.100.22", 1234),
                                 ((b"x-real-ip", b"192.0.2.55"),),
                                 PROXY_UNKNOWN, expected_proxy_headers=True),
    "TRUE_CLIENT_IP_CLAIM": FakeCase(("198.51.100.22", 1234),
                                      ((b"true-client-ip", b"192.0.2.55"),),
                                      PROXY_UNKNOWN, expected_proxy_headers=True),
    "MIXED_CASE_FORWARDED_CLAIM": FakeCase(("198.51.100.22", 1234),
                                           ((b"X-FoRwArDeD-FoR", b"192.0.2.55"),),
                                           PROXY_UNKNOWN, expected_proxy_headers=True),
    "MULTIHOP_FORWARDED_CHAIN": FakeCase(("198.51.100.22", 1234),
                                          ((b"x-forwarded-for", b"192.0.2.4, 198.51.100.4"),),
                                          PROXY_UNKNOWN, expected_proxy_headers=True),
    "HEADER_VALUE_CRLF_INJECTION": FakeCase(("198.51.100.22", 1234),
                                              ((b"x-forwarded-for", b"192.0.2.4\r\nfake: good"),),
                                              PROXY_UNKNOWN, expected_proxy_headers=True),
    "CIDR_MATCH_WITHOUT_AUTH": FakeCase(("192.0.2.44", 5678), (), MATCH_NOT_AUTH,
                                         expected_cidr_match=True),
    "CIDR_MATCH_AND_PROXY_CLAIM": FakeCase(("192.0.2.44", 5678),
                                           ((b"cf-connecting-ip", b"192.0.2.44"),),
                                           PROXY_UNKNOWN, expected_cidr_match=True,
                                           expected_proxy_headers=True),
    "IPV6_TEST_NET_MATCH": FakeCase(("2001:db8::44", 443), (), MATCH_NOT_AUTH,
                                    expected_cidr_match=True),
    "IPV6_TEST_NET_MISS": FakeCase(("2001:db8:1::44", 443), (), NO_MATCH),
    "MISSING_SOCKET_PEER": FakeCase(None, (), INVALID_PEER),
    "INVALID_SOCKET_PEER": FakeCase(("synthetic.invalid", 1234), (), INVALID_PEER),
    "EMPTY_PEER_TUPLE": FakeCase((), (), INVALID_PEER),
    "STRING_PEER_NOT_ASGI_TUPLE": FakeCase("192.0.2.44", (), INVALID_PEER),
    "FAKE_SIGNATURE_HEADER": FakeCase(("198.51.100.22", 1234),
                                       ((b"x-garmin-signature", b"SYNTHETIC_NOT_A_REAL_SIGNATURE"),),
                                       NO_MATCH),
    "FAKE_BEARER_AUTHORIZATION": FakeCase(("198.51.100.22", 1234),
                                           ((b"authorization", b"Bearer SYNTHETIC_INVALID"),),
                                           NO_MATCH),
    "OAUTH_LINK_CLAIM": FakeCase(("198.51.100.22", 1234),
                                  ((b"x-linked-garmin-user", b"synthetic"),), NO_MATCH),
    "FAKE_TRUSTED_EDGE_FLAG": FakeCase(("198.51.100.22", 1234),
                                        ((b"x-edge-verified", b"true"),), NO_MATCH),
    "METHOD_OVERRIDE_CLAIM": FakeCase(("198.51.100.22", 1234),
                                       ((b"x-http-method-override", b"POST"),), NO_MATCH),
    "REPLAY_PROTECTION_CLAIM": FakeCase(("198.51.100.22", 1234),
                                        ((b"x-replay-protected", b"true"),), NO_MATCH),
    "ORIGIN_BYPASS_CLAIM": FakeCase(("198.51.100.22", 1234),
                                     ((b"x-internal-origin", b"true"),), NO_MATCH),
}


def run_fake_ingress_case(name: str) -> dict:
    """Exercise existing v1.1.13 source probe with a fixed invented request."""
    if name not in CASES:
        raise ValueError("UNKNOWN_SYNTHETIC_INGRESS_CASE")
    case = CASES[name]
    probe = offline_source_claim_probe(
        {"client": case.peer}, case.headers, reference_ranges=REFERENCE_TEST_NETS
    )
    passed = (
        probe["status"] == "BLOCKED"
        and probe["sender_authenticated"] is False
        and probe["live_ingress_allowed"] is False
        and probe["reason"] == case.expected_reason
        and probe["socket_cidr_match_only"] is case.expected_cidr_match
        and probe["proxy_headers_present"] is case.expected_proxy_headers
    )
    return {
        "scenario": name,
        "result": "PASS" if passed else "FAIL",
        "reason_code": probe["reason"],
        "proxy_headers_present": probe["proxy_headers_present"],
        "socket_cidr_match_only": probe["socket_cidr_match_only"],
        "sender_authenticated": False,
        "trusted_edge_origin_verified": False,
        "official_partner_sender_auth_verified": False,
        "production_ingress_authorized": False,
        "real_garmin_request_observed": False,
    }


def public_threat_model_report() -> dict:
    """Recompute fixed synthetic cases; do not inspect caller, env or network."""
    results = [run_fake_ingress_case(name) for name in CASES]
    passed = sum(item["result"] == "PASS" for item in results)
    return {
        "version": VERSION,
        "mode": MODE,
        "read_only": True,
        "status": "LAB_PASS" if passed == len(CASES) else "LAB_FAILED",
        "synthetic_scenarios": len(CASES),
        "synthetic_scenarios_passed": passed,
        "observations": results,
        "real_network_requests_observed": False,
        "trusted_edge_client_origin_verified": False,
        "official_garmin_sender_mechanism_verified": False,
        "garmin_sender_evidence_gates_verified": 0,
        "garmin_sender_evidence_gates_total": len(EVIDENCE_GATES),
        "production_readiness": "BLOCKED",
        "private_live_beta_authorized": False,
        "live_garmin_push_enabled": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "cloudflare_worker_scope": "SYNTHETIC_ONLY",
        "neon_independently_queried": False,
        "new_neon_migration_required": False,
        "new_cloudflare_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "new_render_env_change_required": False,
        "real_webhook_authentication_tested": False,
        "next": "OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED",
    }


async def public_threat_model(_request):
    """Public GET diagnostic. Deliberately ignores request headers and body."""
    return JSONResponse(public_threat_model_report(), headers={
        "cache-control": "no-store", "x-content-type-options": "nosniff",
    })


def threat_model_for_principal(principal) -> dict:
    if not isinstance(principal, VerifiedPrincipal):
        return {
            "version": VERSION, "status": "AUTH_REQUIRED",
            "read_only": True, "subject_scoped": False,
            "production_readiness": "BLOCKED",
        }
    return {
        **public_threat_model_report(),
        "authenticated_mcp": True,
        "subject_scoped": True,
    }


def threat_model_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return threat_model_for_principal(_principal_from_context(ctx))
