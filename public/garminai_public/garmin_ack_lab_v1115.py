"""v1.1.15: entirely in-memory, deterministic durable ACK preconditions laboratory.

Not Garmin sender authentication, not a live webhook handler, not a D1/Neon
write or a production SLA test. LAB_TICKS are invented, not elapsed seconds.
No filesystem, database, network, secrets, or real user activity access.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from starlette.responses import JSONResponse

from .identity import VerifiedPrincipal

VERSION = "1.1.15"
MODE = "OFFLINE_DURABLE_ACK_PRECONDITIONS_LAB"
LAB_CUTOFF_TICKS = 12  # invented logical ticks; NEVER a Garmin deadline
SYNTHETIC_EVENT = "SYNTHETIC_ACK_V1115_FIXED"
EVENT_PATTERN = re.compile(r"^SYNTHETIC_[A-Z0-9_]{1,64}$")
EXPECTED = {
    "NOMINAL": 200,
    "DUPLICATE": 200,
    "CONFLICTING_DIGEST": 409,
    "SOURCE_UNVERIFIED": 403,
    "OWNER_UNVERIFIED": 403,
    "PAYLOAD_INVALID": 422,
    "MALFORMED_ID": 422,
    "COMMIT_FAILED": 503,
    "ROLLBACK": 503,
    "READBACK_MISSING": 503,
    "READBACK_MISMATCH": 503,
    "SLOW_READBACK": 503,
    "TIMEOUT_BEFORE_COMMIT": 503,
    "TIMEOUT_AFTER_COMMIT": 503,
}


@dataclass
class MockD1:
    """An isolated, volatile dict simulating *only* transactional ACK rules."""

    committed: dict[str, str] = field(default_factory=dict)
    staged: tuple[str, str] | None = None

    def stage(self, event_id: str, digest: str) -> None:
        self.staged = (event_id, digest)

    def rollback(self) -> None:
        self.staged = None

    def commit(self, *, succeed: bool = True) -> str:
        if not succeed or self.staged is None:
            self.rollback()
            return "FAILED"
        event_id, digest = self.staged
        self.staged = None
        old = self.committed.get(event_id)
        if old is None:
            self.committed[event_id] = digest
            return "INSERTED"
        return "DUPLICATE" if old == digest else "CONFLICT"

    def readback(self, event_id: str) -> str | None:
        return self.committed.get(event_id)


def _digest(payload: str) -> str:
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


def run_synthetic_ack_case(scenario: str) -> dict:
    """Pure, fixed-case lab. Results cannot authorize any external ACK."""
    if scenario not in EXPECTED:
        raise ValueError("UNKNOWN_OFFLINE_SCENARIO")
    store = MockD1()
    clock = 0
    event_id = SYNTHETIC_EVENT
    digest = _digest("SYNTHETIC_ACK_V1115_PAYLOAD")
    committed = False
    readback_matched = False
    duplicate = False

    def finish(status: int, reason: str) -> dict:
        return {
            "scenario": scenario, "mode": MODE, "http_candidate": status,
            "ack_candidate": status == 200, "reason": reason,
            "commit_record_present": committed,
            "readback_matched": readback_matched, "duplicate": duplicate,
            "elapsed_lab_ticks": clock, "lab_cutoff_ticks": LAB_CUTOFF_TICKS,
            "clock_basis": "SYNTHETIC_LOGICAL_TICKS_NOT_GARMIN_SLA",
            "production_ack_authorized": False,
        }

    # The three booleans below are FIXTURE ASSUMPTIONS ONLY, not claims about
    # a live sender, identity, signature, endpoint, or user ownership.
    if scenario == "SOURCE_UNVERIFIED":
        return finish(403, "LAB_SOURCE_PRECONDITION_ABSENT")
    if scenario == "OWNER_UNVERIFIED":
        return finish(403, "LAB_OWNER_PRECONDITION_ABSENT")
    if scenario == "PAYLOAD_INVALID":
        return finish(422, "LAB_PAYLOAD_PRECONDITION_ABSENT")
    if scenario == "MALFORMED_ID":
        event_id = "NOT_SYNTHETIC"
    if EVENT_PATTERN.fullmatch(event_id) is None:
        return finish(422, "LAB_EVENT_ID_INVALID")

    clock += 1
    if scenario in ("DUPLICATE", "CONFLICTING_DIGEST"):
        store.committed[event_id] = digest
    new_digest = _digest("SYNTHETIC_ACK_V1115_CONFLICT") if scenario == "CONFLICTING_DIGEST" else digest
    store.stage(event_id, new_digest)

    if scenario == "ROLLBACK":
        store.rollback()
        return finish(503, "LAB_TRANSACTION_ROLLED_BACK")
    if scenario == "TIMEOUT_BEFORE_COMMIT":
        clock += LAB_CUTOFF_TICKS
        store.rollback()
        return finish(503, "LAB_CUTOFF_BEFORE_COMMIT")

    result = store.commit(succeed=scenario != "COMMIT_FAILED")
    if result == "FAILED":
        return finish(503, "LAB_COMMIT_NOT_CONFIRMED")
    if result == "CONFLICT":
        return finish(409, "LAB_DUPLICATE_DIGEST_CONFLICT")
    duplicate = result == "DUPLICATE"
    committed = True
    clock += 2

    if scenario == "READBACK_MISSING":
        actual = None
    elif scenario == "READBACK_MISMATCH":
        actual = _digest("SYNTHETIC_ACK_V1115_CORRUPT_READBACK")
    else:
        actual = store.readback(event_id)

    if scenario in ("SLOW_READBACK", "TIMEOUT_AFTER_COMMIT"):
        clock += LAB_CUTOFF_TICKS
    else:
        clock += 1

    readback_matched = (actual == new_digest)
    if not readback_matched:
        return finish(503, "LAB_READBACK_NOT_CONFIRMED")
    if clock > LAB_CUTOFF_TICKS:
        return finish(503, "LAB_CUTOFF_AFTER_COMMIT")
    return finish(200, "LAB_DURABLE_ACK_CANDIDATE_ONLY")


def public_ack_lab_report() -> dict:
    """Stateless offline evaluation; NEVER reads D1, Neon, Garmin, or network."""
    observations = [run_synthetic_ack_case(name) for name in EXPECTED]
    passed = all(o["http_candidate"] == EXPECTED[o["scenario"]] for o in observations)
    return {
        "version": VERSION, "mode": MODE, "read_only": True,
        "status": "LAB_PASS" if passed else "LAB_FAILED",
        "synthetic_scenarios": len(EXPECTED),
        "synthetic_scenarios_passed": sum(o["http_candidate"] == EXPECTED[o["scenario"]] for o in observations),
        "observations": observations,
        "lab_clock": "LOGICAL_TICKS_ONLY_NOT_REAL_TIME",
        "official_garmin_ack_deadline_verified": False,
        "official_garmin_sender_mechanism_verified": False,
        "sender_evidence_gates_verified": 0,
        "sender_evidence_gates_total": 6,
        "production_readiness": "BLOCKED",
        "private_live_beta_authorized": False,
        "live_garmin_push_enabled": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "neon_independently_queried": False,
        "new_neon_migration_required": False,
        "new_cloudflare_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "durable_live_ack_validated": False,
        "next": "OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED",
    }


async def public_ack_lab(_request):
    return JSONResponse(public_ack_lab_report(), headers={
        "cache-control": "no-store", "x-content-type-options": "nosniff",
    })


def ack_lab_for_principal(principal) -> dict:
    if not isinstance(principal, VerifiedPrincipal):
        return {
            "version": VERSION, "status": "AUTH_REQUIRED",
            "read_only": True, "subject_scoped": False,
            "production_readiness": "BLOCKED",
        }
    return {
        **public_ack_lab_report(),
        "subject_scoped": True,
        "authenticated_mcp": True,
    }


def ack_lab_from_context(ctx):
    from .garmin_link_v101 import _principal_from_context
    return ack_lab_for_principal(_principal_from_context(ctx))
