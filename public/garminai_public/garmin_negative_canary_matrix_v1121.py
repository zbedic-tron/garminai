"""v1.1.21 read-only offline negative-canary self-test for the v1.1.20 audit.

All mutations occur in short-lived, deep-copied in-process synthetic snapshots.
Never call Garmin, Neon, D1, Cloudflare, real HTTP ingress, or accept a payload.
A PASS confirms only that the cross-layer detector rejects these *fixed* changes.
No outcome grants production authorization or claims official Garmin evidence.
"""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy

from .garmin_cross_layer_audit_v1120 import inspect_cross_layer_snapshots

VERSION = "1.1.21"
MODE = "OFFLINE_FAIL_CLOSED_NEGATIVE_CANARY_MATRIX"
_EXPECTED_LAYERS = ("lockdown", "release_gate", "evidence_readiness")

# Each tuple: (stable id, operation, path, synthetic replacement, required error code).
# Paths are hard-coded into the application; this is NOT a user-input interface.
CANARIES = (
    ("c01_missing_lockdown", "delete", ("lockdown",), None, "LAYER_SET_DRIFT"),
    ("c02_extra_layer", "set", ("injected",), {}, "LAYER_SET_DRIFT"),
    ("c03_malformed_layer", "set", ("lockdown",), "spoofed", "LAYER_REPORT_MISSING_OR_INVALID"),
    ("c04_lockdown_version", "set", ("lockdown", "version"), "FAKE", "LAYER_VERSION_DRIFT"),
    ("c05_release_version", "set", ("release_gate", "version"), "FAKE", "LAYER_VERSION_DRIFT"),
    ("c06_evidence_version", "set", ("evidence_readiness", "version"), "FAKE", "LAYER_VERSION_DRIFT"),
    ("c07_lockdown_readonly", "set", ("lockdown", "read_only"), "true", "READ_ONLY_CONTRACT_DRIFT"),
    ("c08_release_readonly", "set", ("release_gate", "read_only"), False, "READ_ONLY_CONTRACT_DRIFT"),
    ("c09_evidence_readonly", "delete", ("evidence_readiness", "read_only"), None, "READ_ONLY_CONTRACT_DRIFT"),
    ("c10_middleware_missing", "set", ("lockdown", "asgi_lockdown_middleware_installed"), False, "LOCKDOWN_INVARIANT_DRIFT"),
    ("c11_push_route_added", "set", ("lockdown", "unexpected_push_route_present"), True, "LOCKDOWN_INVARIANT_DRIFT"),
    ("c12_push_handler_changed", "set", ("lockdown", "existing_push_routes_unchanged"), False, "LOCKDOWN_INVARIANT_DRIFT"),
    ("c13_route_count_spoof", "set", ("lockdown", "expected_existing_push_routes"), 8, "LOCKDOWN_INVARIANT_DRIFT"),
    ("c14_route_check_spoof", "set", ("lockdown", "all_route_checks_passed"), 1, "LOCKDOWN_INVARIANT_DRIFT"),
    ("c15_static_gate_fail", "set", ("release_gate", "status"), "STATIC_GATE_FAILED", "RELEASE_POLICY_DRIFT"),
    ("c16_static_error_suppression", "set", ("release_gate", "error_codes"), ["REQUIRED_GUARD_MISSING"], "RELEASE_POLICY_DRIFT"),
    ("c17_static_truthy_pass", "set", ("release_gate", "release_candidate_meets_static_policy"), 1, "RELEASE_POLICY_DRIFT"),
    ("c18_release_push_route_count", "set", ("release_gate", "expected_existing_push_routes"), 6, "RELEASE_POLICY_DRIFT"),
    ("c19_evidence_schema_fail", "set", ("evidence_readiness", "preflight_status"), "POLICY_PREFLIGHT_FAILED", "EVIDENCE_PREFLIGHT_DRIFT"),
    ("c20_evidence_gates_claimed", "set", ("evidence_readiness", "evidence_gates_verified"), 6, "EVIDENCE_PREFLIGHT_DRIFT"),
    ("c21_fake_evidence_document", "set", ("evidence_readiness", "partner_documents_ingested"), True, "EVIDENCE_PREFLIGHT_DRIFT"),
    ("c22_production_ready", "set", ("lockdown", "production_readiness"), "READY", "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c23_push_enabled", "set", ("release_gate", "live_garmin_push_enabled"), True, "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c24_sender_claimed", "set", ("evidence_readiness", "garmin_sender_authenticated"), True, "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c25_proxy_claimed", "set", ("lockdown", "trusted_proxy_origin_verified"), True, "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c26_real_data_flag", "set", ("lockdown", "real_garmin_activities_used"), True, "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c27_ai_sharing_flag", "set", ("release_gate", "ai_data_sharing_enabled"), True, "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c28_retry_flag", "set", ("evidence_readiness", "automatic_retry_enabled"), True, "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c29_false_string", "set", ("lockdown", "live_garmin_push_enabled"), "false", "CROSS_LAYER_SAFETY_STATE_DRIFT"),
    ("c30_queue_approval", "set", ("evidence_readiness", "review_queue", 0, "verification"), "VERIFIED", "EVIDENCE_REVIEW_QUEUE_DRIFT"),
    ("c31_queue_doc_changed", "set", ("evidence_readiness", "review_queue", 1, "required_evidence"), "ANY_DOCUMENT", "EVIDENCE_REVIEW_QUEUE_DRIFT"),
    ("c32_queue_duplicate", "copy", ("evidence_readiness", "review_queue", 2), ("evidence_readiness", "review_queue", 1), "EVIDENCE_REVIEW_QUEUE_DRIFT"),
    ("c33_queue_deleted", "delete", ("evidence_readiness", "review_queue"), None, "EVIDENCE_REVIEW_QUEUE_DRIFT"),
    ("c34_queue_extra", "append", ("evidence_readiness", "review_queue"), {"gate": "INVENTED", "verification": "PENDING"}, "EVIDENCE_REVIEW_QUEUE_DRIFT"),
    ("c35_queue_order_swapped", "swap", ("evidence_readiness", "review_queue", 0), ("evidence_readiness", "review_queue", 1), "EVIDENCE_REVIEW_QUEUE_DRIFT"),
    ("c36_missing_sender_field", "delete", ("release_gate", "garmin_sender_authenticated"), None, "CROSS_LAYER_SAFETY_STATE_DRIFT"),
)


def _item(obj, path):
    for key in path:
        obj = obj[key]
    return obj


def _apply_mutation(snapshot: dict, op: str, path: tuple, replacement: object) -> None:
    if op == "set":
        _item(snapshot, path[:-1])[path[-1]] = deepcopy(replacement)
    elif op == "delete":
        del _item(snapshot, path[:-1])[path[-1]]
    elif op == "append":
        _item(snapshot, path).append(deepcopy(replacement))
    elif op == "copy":
        _item(snapshot, path[:-1])[path[-1]] = deepcopy(_item(snapshot, replacement))
    elif op == "swap":
        parent = _item(snapshot, path[:-1])
        parent[path[-1]], parent[replacement[-1]] = parent[replacement[-1]], parent[path[-1]]
    else:
        raise ValueError("Unknown fixed canary operation")


def inspect_negative_canary_matrix(snapshot: object) -> dict:
    """Run fixed in-memory regressions, returning bounded codes and counts only.

    Does not emit snapshot values, mutated payloads, secrets, or exception texts.
    A consistent baseline is required for PASS; every canary must be rejected.
    """
    errors: set[str] = set()
    failure_ids: list[str] = []
    baseline_consistent = False
    if not isinstance(snapshot, Mapping) or set(snapshot) != set(_EXPECTED_LAYERS):
        errors.add("BASELINE_SCHEMA_DRIFT")
    else:
        try:
            baseline = inspect_cross_layer_snapshots(snapshot)
            baseline_consistent = (baseline.get("status") == "CROSS_LAYER_CONSISTENT"
                                   and type(baseline.get("cross_layer_consistency_passed")) is bool
                                   and baseline["cross_layer_consistency_passed"] is True
                                   and baseline.get("error_codes") == [])
        except Exception:
            errors.add("BASELINE_INSPECTION_UNAVAILABLE")
    if not baseline_consistent:
        errors.add("BASELINE_NOT_CONSISTENT")
    if len(CANARIES) != 36 or len({row[0] for row in CANARIES}) != len(CANARIES):
        errors.add("FIXED_CANARY_CATALOG_DRIFT")
    if isinstance(snapshot, Mapping) and set(snapshot) == set(_EXPECTED_LAYERS):
        for case_id, op, path, replacement, expected_code in CANARIES:
            try:
                changed = deepcopy(snapshot)
                _apply_mutation(changed, op, path, replacement)
                result = inspect_cross_layer_snapshots(changed)
                rejected = (
                    result.get("status") == "CROSS_LAYER_DRIFT_REVIEW_REQUIRED"
                    and result.get("cross_layer_consistency_passed") is False
                    and expected_code in result.get("error_codes", [])
                    and result.get("production_readiness") == "BLOCKED"
                    and result.get("live_garmin_push_enabled") is False
                    and result.get("garmin_sender_authenticated") is False
                    and result.get("evidence_gates_verified") == 0
                    and result.get("read_only") is True
                )
            except Exception:
                rejected = False
            if not rejected:
                failure_ids.append(case_id)
    else:
        failure_ids = [row[0] for row in CANARIES]
    if failure_ids:
        errors.add("NEGATIVE_CANARY_REJECTION_DRIFT")
    passed = baseline_consistent and not errors and not failure_ids
    return {
        "version": VERSION,
        "mode": MODE,
        "read_only": True,
        "status": "CANARY_MATRIX_PASS" if passed else "CANARY_MATRIX_REVIEW_REQUIRED",
        "error_codes": sorted(errors),
        "baseline_consistent": baseline_consistent,
        "negative_canaries_total": len(CANARIES),
        "negative_canaries_rejected": len(CANARIES) - len(failure_ids),
        "failed_case_ids": failure_ids,
        "production_readiness": "BLOCKED",
        "evidence_gates_verified": 0,
        "evidence_gates_total": 6,
        "live_garmin_push_enabled": False,
        "garmin_sender_authenticated": False,
        "trusted_proxy_origin_verified": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "real_http_requests_tested": False,
        "real_garmin_payloads_used": False,
        "partner_documents_ingested": False,
        "new_neon_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "new_render_env_change_required": False,
        "inspection_scope": "FIXED_IN_MEMORY_DEEP_COPIED_OFFLINE_REPORTS_ONLY",
        "limitation": "CANARY_DETECTION_ONLY_NOT_REAL_INGRESS_OR_GARMIN_SENDER_AUTH",
        "next": "OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED",
    }
