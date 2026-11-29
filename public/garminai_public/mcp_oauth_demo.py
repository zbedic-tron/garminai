"""v0.8.9: read-only MCP staging tools, fictional subject-scoped data only."""
from mcp.server.fastmcp import Context, FastMCP
from . import core
from .demo_tenant import principal_from_context, activities_for, detail_for

staging_mcp = FastMCP('GarminAI OAuth Staging — Fictional Data', stateless_http=True, json_response=True)


@staging_mcp.tool()
def get_sync_status(ctx: Context) -> dict:
    """Check whether this connector has synchronized Garmin data.

    Returns DEMO_ONLY / NOT_CONNECTED. This is a read-only FICTIONAL demo diagnostic, not
    real Garmin synchronization and not evidence of the user's workouts.
    Requires a verified Neon OAuth identity for every call.
    """
    principal_from_context(ctx)
    return core.status()


@staging_mcp.tool()
def get_activities(ctx: Context, limit: int = 5) -> dict:
    """List 1–10 FICTIONAL training activities for MCP demonstration.

    All records are invented and must never be presented as the caller's
    genuine Garmin workouts. Returned activity IDs are partitioned by the
    verified OAuth subject. Read-only: no network or Garmin account sync.
    """
    return activities_for(principal_from_context(ctx), limit)


@staging_mcp.tool()
def get_demo_activity_details(activity_id: str, ctx: Context) -> dict:
    """Get details of one FICTIONAL demo activity from get_activities.

    Supply activity_id exactly as returned by get_activities in this login.
    Missing/other-user IDs return unknown_demo_activity without disclosing
    whether an activity exists for a different account. Read-only.
    """
    return detail_for(principal_from_context(ctx), activity_id)


@staging_mcp.tool()
def get_garmin_connection_link(ctx: Context) -> dict:
    """Request a private 10-minute Garmin Connect authorization link.

    Only works when the operator has explicitly enabled separate Garmin linking
    and durable encrypted Neon storage. Opening the link requires explicit browser
    confirmation and Garmin's own consent. No Garmin activities are downloaded
    or shared with ChatGPT; Garmin push remains disabled.
    """
    from .garmin_link_v101 import connect_link_from_context
    return connect_link_from_context(ctx)


@staging_mcp.tool()
def get_garmin_connection_status(ctx: Context) -> dict:
    """Check Garmin account-link status only; never reveal userId or tokens.

    Connection does not mean real Garmin data can be read here.
    """
    from .garmin_link_v101 import status_from_context
    return status_from_context(ctx)


@staging_mcp.tool()
async def disconnect_garmin_account(confirmation: str, ctx: Context) -> dict:
    """Revoke this user's linked Garmin authorization and delete local Garmin data.

    Mutating operation: the user must explicitly request disconnection and
    provide the literal confirmation DISCONNECT_GARMIN. Requires authenticated
    Neon subject. Does NOT affect fictional demo training activities.
    """
    from .garmin_link_v101 import disconnect_from_context
    return await disconnect_from_context(ctx, confirmation)


@staging_mcp.tool()
def run_synthetic_push_rehearsal(confirmation: str, ctx: Context) -> dict:
    """Explicitly test Neon push inbox with ONE synthetic activity (no Garmin API calls).

    Requires the exact confirmation RUN_SYNTHETIC_REHEARSAL and operator opt-in
    GARMINAI_PUSH_REHEARSAL_STAGING_ENABLED=1. Saves at most one marked fictional
    inbox row for the verified Neon user and proves a repeated insert is ignored.
    No real Garmin workouts, tokens, AI sharing, or public push ingress.
    """
    from .garmin_push_e2e_v112 import rehearse_from_context
    return rehearse_from_context(ctx, confirmation)


@staging_mcp.tool()
def run_synthetic_edge_to_neon_rehearsal(confirmation: str, ctx: Context) -> dict:
    """Explicitly move ONE fictional receipt Cloudflare D1 -> Neon via the caller's verified subject.

    Requires RUN_SYNTHETIC_EDGE_TO_NEON and the operator-staged bridge secret +
    GARMINAI_EDGE_BRIDGE_STAGING_ENABLED=1. D1 receipt is ACKed only after
    Neon durable commit. Retry is idempotent. No real Garmin activities,
    public Render webhook, Garmin push or AI data sharing.
    """
    from .garmin_edge_to_neon_v117 import deliver_from_context
    return deliver_from_context(ctx,confirmation)


@staging_mcp.tool()
def run_synthetic_delivery_recovery(confirmation: str, scenario: str, ctx: Context) -> dict:
    """Operator-confirmed FICTIONAL D1->Neon failure/recovery scenario (v1.1.8).

    Confirmation: RUN_SYNTHETIC_DELIVERY_RECOVERY; operator must separately
    set GARMINAI_EDGE_RECOVERY_STAGING_ENABLED=1. Allowed scenario values:
    SIMULATE_RENDER_DELAY, SIMULATE_NEON_UNAVAILABLE,
    SIMULATE_D1_ACK_UNAVAILABLE, RECOVER. No actual service outage is induced.
    Neon writes only in ACK-omission and RECOVER modes; one fixed synthetic
    event per verified subject. Never reads real Garmin activities or opens
    Garmin ingress, and does not schedule background retries.
    """
    from .garmin_delivery_recovery_v118 import rehearse_from_context
    return rehearse_from_context(ctx, confirmation, scenario)


@staging_mcp.tool()
def get_synthetic_delivery_recovery_status(ctx: Context) -> dict:
    """READ ONLY caller-scoped state of fictional D1 recovery receipt.

    Returns only pending/acknowledged and count of claim attempts, never
    account identifiers, activity contents, Garmin data, or service secrets.
    Does not independently audit Neon and is not production readiness.
    """
    from .garmin_delivery_recovery_v118 import status_from_context
    return status_from_context(ctx)


@staging_mcp.tool()
def get_synthetic_delivery_observability(ctx: Context) -> dict:
    """READ ONLY v1.1.8 D1 receipt state and bounded manual retry budget (v1.1.9).

    Identity-scoped; returns no personal identifier, token or Garmin data.
    No new database, scheduler, independent Neon check or production SLA.
    """
    from .garmin_delivery_observability_v119 import observe_from_context
    return observe_from_context(ctx)


@staging_mcp.tool()
def run_synthetic_delivery_safe_retry(confirmation: str, ctx: Context) -> dict:
    """Retry an EXISTING PENDING fictional receipt once, only with explicit consent.

    Requires RUN_SYNTHETIC_SAFE_RETRY and operator opt-in
    GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED=1. Never retries ACKED
    receipts. Bounds attempts application-side (not a distributed quota).
    No live Garmin data, public push, automatic retry or AI sharing.
    """
    from .garmin_delivery_observability_v119 import manual_retry_from_context
    return manual_retry_from_context(ctx, confirmation)


@staging_mcp.tool()
def get_synthetic_delivery_integrity(ctx: Context) -> dict:
    """Independently READ ONLY compare ONE known fictional D1 receipt with Neon.

    Authenticated subject only. Uses Neon RLS and a read-only transaction to
    check the fixed v1.1.8 synthetic row, never scans real Garmin activities.
    Returns only coarse integrity states; no IDs, payloads, secrets or tokens.
    No writes, scheduler, live push or AI sharing.
    """
    from .garmin_delivery_integrity_v1110 import integrity_from_context
    return integrity_from_context(ctx)


@staging_mcp.tool()
def get_synthetic_delivery_monitor(ctx: Context) -> dict:
    """READ ONLY v1.1.11: user-scoped fictional backlog, attempt budget and code-only journal.

    No source identifiers, activity payloads, secrets, real Garmin data or
    production claims. The Worker inspect route cannot mutate D1.
    """
    from .garmin_delivery_monitor_v1111 import monitor_from_context
    return monitor_from_context(ctx)


@staging_mcp.tool()
def run_synthetic_delivery_monitor_scenario(confirmation: str, scenario: str, ctx: Context) -> dict:
    """Operator-approved v1.1.11 fictional claim/fault/recovery laboratory.

    Requires RUN_SYNTHETIC_MONITOR_V1111 AND
    GARMINAI_EDGE_MONITOR_STAGING_ENABLED=1. Scenarios: SEED_PENDING,
    SIMULATE_NEON_UNAVAILABLE, SIMULATE_ACK_UNAVAILABLE, RECOVER.
    Cloudflare D1 enforces four atomic claims; no scheduled retry or Garmin push.
    """
    from .garmin_delivery_monitor_v1111 import scenario_from_context
    return scenario_from_context(ctx, confirmation, scenario)


@staging_mcp.tool()
def get_synthetic_operational_readiness(ctx: Context) -> dict:
    """READ ONLY v1.1.12 operational checklist for the authenticated subject.

    Separately checks the earlier fictional v1.1.8 D1+Neon RLS receipt and
    v1.1.11 D1-only monitor, plus disabled synthetic operator flags. No writes,
    no real Garmin Activity API, no live push, no production authorization.
    A synthetic PASS is NEVER a Garmin sender/contract/deadline approval.
    """
    from .garmin_operational_readiness_v1112 import operational_from_context
    return operational_from_context(ctx)


@staging_mcp.tool()
def get_garmin_sender_trust_audit(ctx: Context) -> dict:
    """READ ONLY v1.1.13 sender-trust gaps and fail-closed operator checklist.

    Authenticated caller, but the user's Garmin OAuth linkage is NOT proof of
    webhook sender identity. Never reads real activities, accepts pushes,
    signs requests, stores data, or enables live endpoints. No secret/IP leaks.
    """
    from .garmin_sender_trust_v1113 import sender_trust_from_context
    return sender_trust_from_context(ctx)


@staging_mcp.tool()
def get_garmin_sender_evidence_contract(ctx: Context) -> dict:
    """READ ONLY v1.1.14 Garmin sender evidence checklist, verified caller only.

    This does not authenticate live Garmin webhook senders, accept payloads,
    change databases, start retries, or grant production readiness.
    """
    from .garmin_sender_evidence_v1114 import evidence_from_context
    return evidence_from_context(ctx)


@staging_mcp.tool()
def get_synthetic_ack_preconditions_lab(ctx: Context) -> dict:
    """READ ONLY v1.1.15 fixed synthetic durable ACK preconditions lab.

    Uses in-memory fictional events only. No Neon, D1, Garmin, network,
    live webhook, real activity, secrets, mutation or production ACK.
    Requires existing authenticated MCP identity.
    """
    from .garmin_ack_lab_v1115 import ack_lab_from_context
    return ack_lab_from_context(ctx)


@staging_mcp.tool()
def get_synthetic_ingress_threat_model(ctx: Context) -> dict:
    """READ ONLY v1.1.16 trusted ingress spoofing threat model, fictional cases.

    Requires authenticated subject. Does not parse real headers, verify Garmin
    senders, read/write Neon/D1, accept webhook payloads or enable live push.
    """
    from .garmin_ingress_threat_model_v1116 import threat_model_from_context
    return threat_model_from_context(ctx)


@staging_mcp.tool()
def get_garmin_production_lockdown(ctx: Context) -> dict:
    """READ ONLY v1.1.17 authenticated in-process Garmin push lockdown audit.

    Reports current ASGI middleware and protected routes only. Never reads
    requests, secrets, Neon/D1, Garmin or user activities. Not sender proof.
    """
    from .garmin_production_lock_v1117 import lockdown_from_context
    return lockdown_from_context(ctx)


@staging_mcp.tool()
def get_garmin_release_security_gate(ctx: Context) -> dict:
    """READ ONLY v1.1.18 source policy gate for the current local checkout.

    Requires a verified principal. Does not authenticate Garmin sender, read
    customer activities or access Neon, D1, Garmin, network or external URLs.
    """
    from .garmin_release_gate_http_v1118 import release_gate_from_context
    return release_gate_from_context(ctx)


@staging_mcp.tool()
def get_garmin_sender_evidence_readiness(ctx: Context) -> dict:
    """READ ONLY v1.1.19 official sender evidence-review preflight checklist.

    Requires authenticated MCP principal. Six existing evidence gates remain
    PENDING (0/6); does not ingest documents, accept claimed approvals,
    authenticate Garmin senders, or access Garmin, D1, Neon or real activities.
    """
    from .garmin_sender_evidence_readiness_http_v1119 import evidence_readiness_from_context
    return evidence_readiness_from_context(ctx)


@staging_mcp.tool()
def get_garmin_cross_layer_safety_audit(ctx: Context) -> dict:
    """READ ONLY v1.1.20 three-layer Garmin push safety consistency audit.

    No documents, network, real Garmin data or writes. A PASS never
    authenticates Garmin senders or permits production ingestion.
    """
    from .garmin_cross_layer_audit_http_v1120 import cross_layer_audit_from_context
    return cross_layer_audit_from_context(ctx)


@staging_mcp.tool()
def get_garmin_negative_canary_matrix(ctx: Context) -> dict:
    """READ ONLY v1.1.21 fixed negative-canary matrix for offline safety checks.

    Rejects 36 fictional in-memory guard mutations using the existing
    cross-layer detector. No Garmin data, real HTTP, Neon, D1, secrets,
    writes, production authorization, or official sender validation.
    Requires authenticated and subject-scoped MCP identity.
    """
    from .garmin_negative_canary_http_v1121 import negative_canary_from_context
    return negative_canary_from_context(ctx)
