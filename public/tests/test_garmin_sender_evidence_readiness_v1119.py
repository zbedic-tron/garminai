"""v1.1.19 pure, synthetic-only evidence preflight. No real partner documents."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from garminai_public.garmin_sender_evidence_v1114 import GATE_EVIDENCE
from garminai_public.garmin_sender_trust_v1113 import EVIDENCE_GATES
from garminai_public.garmin_sender_evidence_readiness_v1119 import (
    EXPECTED_GATE_COUNT, REVIEW_TRACKS, VERSION, inspect_evidence_manifest,
    pending_evidence_manifest, public_evidence_readiness_report,
)


def changed(mutator):
    packet = pending_evidence_manifest()
    mutator(packet)
    return packet


class EvidenceReviewPreflightTests(unittest.TestCase):
    def test_version_and_fixed_contract(self):
        self.assertEqual(VERSION, "1.1.19")
        self.assertEqual(tuple(GATE_EVIDENCE), EVIDENCE_GATES)
        self.assertEqual(EXPECTED_GATE_COUNT, len(EVIDENCE_GATES))
        self.assertEqual(len(REVIEW_TRACKS), 6)
        self.assertEqual(len(set(REVIEW_TRACKS)), 6)

    def test_fresh_skeleton_every_time(self):
        one = pending_evidence_manifest()
        one["gates"][0]["verification"] = "FAKE_APPROVAL"
        two = pending_evidence_manifest()
        self.assertEqual(two["gates"][0]["verification"], "PENDING")
        self.assertEqual([x["gate"] for x in two["gates"]], list(EVIDENCE_GATES))

    def test_canonical_pending_skeleton_pass_is_not_production_ready(self):
        report = inspect_evidence_manifest(pending_evidence_manifest())
        self.assertEqual(report["preflight_status"], "POLICY_PREFLIGHT_PASS")
        self.assertTrue(report["schema_integrity_passed"])
        self.assertEqual(report["error_codes"], [])
        self.assertEqual(report["evidence_review_status"], "OFFICIAL_EVIDENCE_NOT_RECEIVED")
        self.assertEqual(report["evidence_gates_verified"], 0)
        self.assertEqual(report["evidence_gates_total"], 6)
        self.assertEqual(report["production_readiness"], "BLOCKED")
        self.assertFalse(report["garmin_sender_authenticated"])
        self.assertFalse(report["trusted_proxy_origin_verified"])
        self.assertFalse(report["live_garmin_push_enabled"])
        self.assertFalse(report["candidate_submission_enabled"])
        self.assertFalse(report["partner_documents_ingested"])

    def test_public_report_lists_exact_six_real_existing_gate_names(self):
        report = public_evidence_readiness_report()
        self.assertEqual(report["status"], "REVIEW_REQUIRED")
        self.assertEqual(report["preflight_status"], "POLICY_PREFLIGHT_PASS")
        self.assertEqual([x["gate"] for x in report["review_queue"]], list(EVIDENCE_GATES))
        self.assertEqual([x["required_evidence"] for x in report["review_queue"]], list(GATE_EVIDENCE.values()))
        self.assertEqual([x["review_track"] for x in report["review_queue"]], list(REVIEW_TRACKS))
        self.assertEqual({x["verification"] for x in report["review_queue"]}, {"PENDING"})
        self.assertTrue(report["review_queue_is_internal_planning_only"])
        self.assertFalse(report["official_garmin_sender_spec_available"])
        self.assertNotIn("artifact_metadata", str(report))

    def test_negative_fixtures_reject_forged_approvals_and_manifest_tampering(self):
        probes = [
            ("none", None, "INVALID_MANIFEST_SHAPE"),
            ("scalar", "FICTIONAL", "INVALID_MANIFEST_SHAPE"),
            ("list", [], "INVALID_MANIFEST_SHAPE"),
            ("top_extra", changed(lambda x: x.update({"authorization": True})), "MANIFEST_FIELDS_CHANGED"),
            ("top_missing", changed(lambda x: x.pop("schema_version")), "MANIFEST_FIELDS_CHANGED"),
            ("version_false", changed(lambda x: x.update(schema_version=False)), "UNSUPPORTED_SCHEMA_VERSION"),
            ("version_future", changed(lambda x: x.update(schema_version=2)), "UNSUPPORTED_SCHEMA_VERSION"),
            ("missing_gates", changed(lambda x: x.pop("gates")), "INVALID_GATE_COLLECTION"),
            ("gates_string", changed(lambda x: x.update(gates="untrusted")), "INVALID_GATE_COLLECTION"),
            ("gates_dict", changed(lambda x: x.update(gates={"0": "x"})), "INVALID_GATE_COLLECTION"),
            ("missing_gate", changed(lambda x: x["gates"].pop()), "GATE_COUNT_DRIFT"),
            ("extra_gate", changed(lambda x: x["gates"].append(deepcopy(x["gates"][0]))), "GATE_COUNT_DRIFT"),
            ("reordered", changed(lambda x: x["gates"].reverse()), "GATE_ORDER_OR_IDENTITY_CHANGED"),
            ("duplicate", changed(lambda x: x["gates"].__setitem__(1, deepcopy(x["gates"][0]))), "DUPLICATE_GATE"),
            ("unknown_gate", changed(lambda x: x["gates"][0].update(gate="UNKNOWN")), "GATE_ORDER_OR_IDENTITY_CHANGED"),
            ("wrong_requirement", changed(lambda x: x["gates"][0].update(required_evidence="OAUTH_LOGIN")), "REQUIRED_EVIDENCE_CHANGED"),
            ("fake_verified", changed(lambda x: x["gates"][0].update(verification="VERIFIED")), "SELF_ATTESTED_APPROVAL_FORBIDDEN"),
            ("fake_approved", changed(lambda x: x["gates"][0].update(verification="APPROVED")), "SELF_ATTESTED_APPROVAL_FORBIDDEN"),
            ("fake_true", changed(lambda x: x["gates"][0].update(verification=True)), "SELF_ATTESTED_APPROVAL_FORBIDDEN"),
            ("raw_document", changed(lambda x: x["gates"][0].update(artifact_metadata={"private_spec": "SECRET_DO_NOT_COPY"})), "DOCUMENT_OR_REFERENCE_INPUT_FORBIDDEN"),
            ("external_url", changed(lambda x: x["gates"][0].update(artifact_metadata="https://private.example.invalid")), "DOCUMENT_OR_REFERENCE_INPUT_FORBIDDEN"),
            ("fake_signature", changed(lambda x: x["gates"][0].update(artifact_metadata="sha256=FAKE")), "DOCUMENT_OR_REFERENCE_INPUT_FORBIDDEN"),
            ("unsolicited_field", changed(lambda x: x["gates"][0].update(source_ip="203.0.113.1")), "GATE_FIELDS_CHANGED"),
            ("missing_field", changed(lambda x: x["gates"][0].pop("verification")), "GATE_FIELDS_CHANGED"),
            ("unstructured_item", changed(lambda x: x["gates"].__setitem__(0, ["NOT_A_GATE"])), "INVALID_GATE_RECORD"),
        ]
        self.assertGreaterEqual(len(probes), 24)
        for label, candidate, expected in probes:
            with self.subTest(label=label):
                report = inspect_evidence_manifest(candidate)
                self.assertEqual(report["preflight_status"], "POLICY_PREFLIGHT_FAILED")
                self.assertIn(expected, report["error_codes"])
                self.assertEqual(report["evidence_gates_verified"], 0)
                self.assertEqual(report["production_readiness"], "BLOCKED")
                self.assertFalse(report["live_garmin_push_enabled"])
                self.assertNotIn("SECRET_DO_NOT_COPY", json.dumps(report))
                self.assertNotIn("private.example.invalid", json.dumps(report))
                self.assertNotIn("203.0.113.1", json.dumps(report))

    def test_canonical_reference_gate_drift_is_rejected(self):
        # A fake internal code change must not silently pass preflight.
        with patch("garminai_public.garmin_sender_evidence_readiness_v1119.GATE_EVIDENCE", {"ONLY_ONE": "FAKE"}):
            report = inspect_evidence_manifest(pending_evidence_manifest())
        self.assertEqual(report["preflight_status"], "POLICY_PREFLIGHT_FAILED")
        self.assertIn("CANONICAL_EVIDENCE_GATES_DRIFT", report["error_codes"])

    def test_public_is_privacy_preserving(self):
        report = public_evidence_readiness_report()
        for name in ("live_garmin_push_enabled", "real_garmin_activities_used", "ai_data_sharing_enabled",
                     "automatic_retry_enabled", "garmin_sender_authenticated", "partner_documents_ingested",
                     "candidate_submission_enabled", "new_neon_migration_required", "new_cloudflare_worker_deploy_required"):
            with self.subTest(name=name):
                self.assertFalse(report[name])
        for word in ("DATABASE_URL", "client_secret", "x-garmin-signature", "private_key"):
            self.assertNotIn(word, json.dumps(report))

    def test_source_does_not_use_network_database_or_environment(self):
        src = (Path(__file__).resolve().parents[1] / "garminai_public/garmin_sender_evidence_readiness_v1119.py").read_text(encoding="utf-8")
        for forbidden in ("import requests", "import httpx", "import os", "import psycopg", "open(", "write_text(", "GarminClient", "getenv("):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, src)


if __name__ == "__main__":
    unittest.main()
