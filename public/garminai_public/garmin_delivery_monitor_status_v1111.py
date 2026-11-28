"""v1.1.11 public configuration-only diagnostic. No user/D1/Neon queries."""
import os
from starlette.responses import JSONResponse


def monitor_config_status(env=None):
    e = os.environ if env is None else env
    return {
        'version':'1.1.11', 'mode':'SYNTHETIC_MONITOR_CONFIG_READ_ONLY',
        'private_history_via_authenticated_mcp_only':True,
        'operator_synthetic_test_enabled':e.get('GARMINAI_EDGE_MONITOR_STAGING_ENABLED') == '1',
        'existing_cloudflare_d1_additive_schema_required':True,
        'existing_neon_migration_required':False,
        'd1_atomic_attempt_cap':4,
        'bounded_code_only_history':True,
        'delivery_age_bucket_not_sla':True,
        'automatic_retry_enabled':False, 'real_garmin_push_enabled':False,
        'real_garmin_activities_used':False, 'ai_data_sharing_enabled':False,
        'production_readiness':'BLOCKED',
        'next':'Deploy additive synthetic-only D1 schema and existing Worker; use private MCP after operator opt-in. Never configure Garmin endpoints.'}


async def public_monitor_status(_request):
    return JSONResponse(monitor_config_status(),headers={
        'cache-control':'no-store','x-content-type-options':'nosniff'})
