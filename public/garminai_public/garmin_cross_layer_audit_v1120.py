"""v1.1.20: pure, bounded, fail-closed consistency audit of three offline guards.

Checks consistency only; neither verifies partner evidence nor authenticates any
Garmin webhook. Accepts synthetic snapshots for CI. Never returns source data,
provided payloads, secrets, tenant data, or an authorization decision.
"""
from __future__ import annotations

from collections.abc import Mapping

from .garmin_sender_evidence_readiness_v1119 import REVIEW_TRACKS
from .garmin_sender_evidence_v1114 import GATE_EVIDENCE
from .garmin_sender_trust_v1113 import EVIDENCE_GATES

VERSION = "1.1.20"
MODE = "OFFLINE_CROSS_LAYER_SAFETY_AUDIT"
EXPECTED_VERSIONS = {
    "lockdown": "1.1.17",
    "release_gate": "1.1.18",
    "evidence_readiness": "1.1.19",
}
EXPECTED_PUSH_ROUTES = 7
EXPECTED_GATES = 6


def _exact(report: Mapping, field: str, value: object) -> bool:
    """No truthy coercion: strings like 'false' and integers like 1 fail."""
    candidate = report.get(field)
    return type(candidate) is type(value) and candidate == value


def inspect_cross_layer_snapshots(candidate: object) -> dict:
    """Validate a known, fixed snapshot schema; return error *codes* only.

    This is a consistency check across trusted in-process offline reporters.
    Passing fabricated inputs does not establish actual sender provenance.
    """
    errors: set[str] = set()
    reports: dict[str, Mapping] = {}
    layer_errors: dict[str, set[str]] = {name: set() for name in EXPECTED_VERSIONS}

    def mark(name: str, code: str) -> None:
        errors.add(code)
        layer_errors[name].add(code)
    if not isinstance(candidate, Mapping) or set(candidate) != set(EXPECTED_VERSIONS):
        errors.add("LAYER_SET_DRIFT")
    if isinstance(candidate, Mapping):
        for name in EXPECTED_VERSIONS:
            value = candidate.get(name)
            if not isinstance(value, Mapping):
                mark(name, "LAYER_REPORT_MISSING_OR_INVALID")
            else:
                reports[name] = value
    if tuple(GATE_EVIDENCE) != tuple(EVIDENCE_GATES) or len(EVIDENCE_GATES) != EXPECTED_GATES:
        errors.add("CANONICAL_GATE_CONTRACT_DRIFT")
    if len(REVIEW_TRACKS) != EXPECTED_GATES:
        errors.add("REVIEW_TRACK_COUNT_DRIFT")

    for name, report in reports.items():
        if not _exact(report, "version", EXPECTED_VERSIONS[name]):
            mark(name, "LAYER_VERSION_DRIFT")
        if not _exact(report, "read_only", True):
            mark(name, "READ_ONLY_CONTRACT_DRIFT")
        for field, expected in (
            ("production_readiness", "BLOCKED"),
            ("live_garmin_push_enabled", False),
            ("real_garmin_activities_used", False),
            ("ai_data_sharing_enabled", False),
            ("automatic_retry_enabled", False),
            ("garmin_sender_authenticated", False),
            ("trusted_proxy_origin_verified", False),
        ):
            if not _exact(report, field, expected):
                mark(name, "CROSS_LAYER_SAFETY_STATE_DRIFT")
        if name == "lockdown":
            if not all(_exact(report, field, value) for field, value in (
                ("status", "LOCKED_ROUTE_SNAPSHOT"),
                ("asgi_lockdown_middleware_installed", True),
                ("existing_push_routes_unchanged", True),
                ("unexpected_push_route_present", False),
                ("all_route_checks_passed", True),
                ("expected_existing_push_routes", EXPECTED_PUSH_ROUTES),
                ("sender_evidence_gates_verified", 0),
                ("sender_evidence_gates_total", EXPECTED_GATES),
            )):
                mark(name, "LOCKDOWN_INVARIANT_DRIFT")
        elif name == "release_gate":
            if not all(_exact(report, field, value) for field, value in (
                ("status", "STATIC_GATE_PASS"),
                ("error_codes", []),
                ("release_candidate_meets_static_policy", True),
                ("expected_existing_push_routes", EXPECTED_PUSH_ROUTES),
                ("sender_evidence_gates_verified", 0),
                ("evidence_gates_verified", 0),
                ("evidence_gates_total", EXPECTED_GATES),
            )):
                mark(name, "RELEASE_POLICY_DRIFT")
        elif name == "evidence_readiness":
            if not all(_exact(report, field, value) for field, value in (
                ("status", "REVIEW_REQUIRED"),
                ("preflight_status", "POLICY_PREFLIGHT_PASS"),
                ("error_codes", []),
                ("schema_integrity_passed", True),
                ("evidence_review_status", "OFFICIAL_EVIDENCE_NOT_RECEIVED"),
                ("evidence_gates_verified", 0),
                ("evidence_gates_total", EXPECTED_GATES),
                ("official_garmin_sender_spec_available", False),
                ("candidate_submission_enabled", False),
                ("partner_documents_ingested", False),
            )):
                mark(name, "EVIDENCE_PREFLIGHT_DRIFT")
            queue = report.get("review_queue")
            expected_queue = [
                {"gate": gate, "required_evidence": GATE_EVIDENCE[gate],
                 "review_track": REVIEW_TRACKS[i], "verification": "PENDING"}
                for i, gate in enumerate(EVIDENCE_GATES)
            ]
            if type(queue) is not list or queue != expected_queue:
                mark(name, "EVIDENCE_REVIEW_QUEUE_DRIFT")

    layer_integrity = {
        name: name in reports and not layer_errors[name]
        and not (name == "evidence_readiness" and errors.intersection({
            "CANONICAL_GATE_CONTRACT_DRIFT", "REVIEW_TRACK_COUNT_DRIFT"}))
        for name in EXPECTED_VERSIONS
    }
    # Do not include any untrusted input values or exception details in output.
    return {
        "version": VERSION,
        "mode": MODE,
        "read_only": True,
        "status": "CROSS_LAYER_CONSISTENT" if not errors else "CROSS_LAYER_DRIFT_REVIEW_REQUIRED",
        "error_codes": sorted(errors),
        "cross_layer_consistency_passed": not errors,
        "checked_layers": len(EXPECTED_VERSIONS),
        "layer_checks": layer_integrity,
        "expected_existing_push_routes": EXPECTED_PUSH_ROUTES,
        "evidence_gates_verified": 0,
        "evidence_gates_total": EXPECTED_GATES,
        "production_readiness": "BLOCKED",
        "live_garmin_push_enabled": False,
        "garmin_sender_authenticated": False,
        "trusted_proxy_origin_verified": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "partner_documents_ingested": False,
        "real_http_requests_tested": False,
        "neon_independently_queried": False,
        "new_neon_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "new_render_env_change_required": False,
        "inspection_scope": "IN_PROCESS_ROUTE_LOCAL_SOURCE_AND_PENDING_SCHEMA_ONLY",
        "limitation": "CONSISTENCY_ONLY_NOT_OFFICIAL_EVIDENCE_NOT_REAL_SENDER_AUTH",
        "next": "OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED",
    }
