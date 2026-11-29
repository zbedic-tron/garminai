"""GarminAI v1.1.19: immutable offline evidence-review *preflight*.

Only the existing six public evidence requirements are represented. No partner
specification is inferred, no document is uploaded or read, and a schema PASS
cannot attest to Garmin webhook sender identity or enable a production route.

The pure validator is for synthetic local/CI fixtures only. The HTTP and MCP
adapters accept no user-supplied evidence payload or claimed gate status.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from .garmin_sender_evidence_v1114 import GATE_EVIDENCE
from .garmin_sender_trust_v1113 import EVIDENCE_GATES

VERSION = "1.1.19"
MODE = "OFFLINE_SENDER_EVIDENCE_REVIEW_PREFLIGHT"
SCHEMA_VERSION = 1
EXPECTED_GATE_COUNT = 6
_ENTRY_FIELDS = frozenset({"gate", "required_evidence", "verification", "artifact_metadata"})
_DOCUMENT_INPUT_FORBIDDEN = True

# This is our internal review triage, NOT an official Garmin requirement or an
# assertion about an available signature mechanism, IP range or ACK SLA.
REVIEW_TRACKS = (
    "OFFICIAL_PARTNER_SPEC",
    "TRUST_BOUNDARY_REVIEW",
    "SENDER_AUTH_NEGATIVE_POSITIVE_TESTS",
    "AUTHORIZED_ACK_DURABILITY_REVIEW",
    "CONSENT_OWNERSHIP_REVIEW",
    "PARTNER_CONTRACT_AI_SHARING_REVIEW",
)


def pending_evidence_manifest() -> dict:
    """Return a NEW copy of the one allowed no-evidence, no-secrets skeleton."""
    return {
        "schema_version": SCHEMA_VERSION,
        "gates": [
            {"gate": gate, "required_evidence": requirement,
             "verification": "PENDING", "artifact_metadata": None}
            for gate, requirement in GATE_EVIDENCE.items()
        ],
    }


def inspect_evidence_manifest(candidate: object) -> dict:
    """Reject invented approvals/unknown fields; report error CODES only.

    This is *not* an evidence verifier. Even a passing candidate represents
    zero reviewed documents, zero verified gates, and zero live authorization.
    Caller data is never included in the result, serialized, logged or stored.
    """
    errors: set[str] = set()
    if tuple(GATE_EVIDENCE) != tuple(EVIDENCE_GATES) or len(EVIDENCE_GATES) != EXPECTED_GATE_COUNT:
        errors.add("CANONICAL_EVIDENCE_GATES_DRIFT")
    if len(REVIEW_TRACKS) != EXPECTED_GATE_COUNT:
        errors.add("REVIEW_TRACK_COUNT_DRIFT")
    if not isinstance(candidate, Mapping):
        errors.add("INVALID_MANIFEST_SHAPE")
    else:
        if set(candidate) != {"schema_version", "gates"}:
            errors.add("MANIFEST_FIELDS_CHANGED")
        if type(candidate.get("schema_version")) is not int or candidate.get("schema_version") != SCHEMA_VERSION:
            errors.add("UNSUPPORTED_SCHEMA_VERSION")
        entries = candidate.get("gates")
        if isinstance(entries, (str, bytes, bytearray)) or not isinstance(entries, Sequence):
            errors.add("INVALID_GATE_COLLECTION")
        else:
            if len(entries) != EXPECTED_GATE_COUNT:
                errors.add("GATE_COUNT_DRIFT")
            identifiers = []
            for position, record in enumerate(entries):
                if not isinstance(record, Mapping):
                    errors.add("INVALID_GATE_RECORD")
                    continue
                if set(record) != _ENTRY_FIELDS:
                    errors.add("GATE_FIELDS_CHANGED")
                gate = record.get("gate")
                identifiers.append(gate if isinstance(gate, str) else None)
                if position >= len(EVIDENCE_GATES) or gate != EVIDENCE_GATES[position]:
                    errors.add("GATE_ORDER_OR_IDENTITY_CHANGED")
                expected = GATE_EVIDENCE.get(gate) if isinstance(gate, str) else None
                if expected is None or record.get("required_evidence") != expected:
                    errors.add("REQUIRED_EVIDENCE_CHANGED")
                if record.get("verification") != "PENDING":
                    errors.add("SELF_ATTESTED_APPROVAL_FORBIDDEN")
                if record.get("artifact_metadata") is not None:
                    errors.add("DOCUMENT_OR_REFERENCE_INPUT_FORBIDDEN")
            if len(identifiers) != len(set(identifiers)):
                errors.add("DUPLICATE_GATE")
    return {
        "version": VERSION,
        "mode": MODE,
        "read_only": True,
        "preflight_status": "POLICY_PREFLIGHT_PASS" if not errors else "POLICY_PREFLIGHT_FAILED",
        "error_codes": sorted(errors),
        "schema_integrity_passed": not errors,
        "evidence_review_status": "OFFICIAL_EVIDENCE_NOT_RECEIVED",
        "evidence_gates_verified": 0,
        "evidence_gates_total": EXPECTED_GATE_COUNT,
        "production_readiness": "BLOCKED",
        "live_garmin_push_enabled": False,
        "garmin_sender_authenticated": False,
        "trusted_proxy_origin_verified": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "partner_documents_ingested": False,
        "candidate_submission_enabled": False,
        "new_neon_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "new_render_env_change_required": False,
        "real_http_requests_tested": False,
        "next": "OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED",
        "limitation": "SCHEMA_ONLY_NOT_OFFICIAL_EVIDENCE_NOT_SENDER_AUTHENTICATION",
    }


def public_evidence_readiness_report() -> dict:
    """Fixed, redacted, offline-only report. No request-parameter intake."""
    result = inspect_evidence_manifest(pending_evidence_manifest())
    return {
        **result,
        "status": "REVIEW_REQUIRED" if result["schema_integrity_passed"] else "REVIEW_POLICY_DRIFT",
        "review_queue": [
            {"gate": gate, "required_evidence": GATE_EVIDENCE[gate],
             "review_track": REVIEW_TRACKS[i], "verification": "PENDING"}
            for i, gate in enumerate(EVIDENCE_GATES)
        ],
        "review_queue_is_internal_planning_only": True,
        "official_garmin_sender_spec_available": False,
        "intake_scope": "FIXED_SCHEMA_OFFLINE_NO_DOCUMENTS",
    }
