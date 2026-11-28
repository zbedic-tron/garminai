"""v1.1.10 public, configuration-only status. Never queries D1/Neon."""
import os
from starlette.responses import JSONResponse


def integrity_config_status(env=None):
    e = os.environ if env is None else env
    return {
        'version': '1.1.10',
        'mode': 'SYNTHETIC_RECEIPT_INTEGRITY_READ_ONLY',
        'private_neon_audit_via_authenticated_mcp_only': True,
        'garmin_push_enabled': False,
        'ai_data_sharing_enabled': False,
        'real_garmin_activities_used': False,
        'operator_manual_retry_enabled': e.get('GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED') == '1',
        'automatic_retry_enabled': False,
        'new_neon_migration_required': False,
        'new_cloudflare_migration_required': False,
        'historical_failure_details_recorded': False,
        'delivery_age_available': False,
        'production_readiness': 'BLOCKED',
        'next': 'Use get_synthetic_delivery_integrity via authenticated GarminAI MCP. Public route never reads private rows.',
    }


async def public_integrity_config_status(_request):
    return JSONResponse(integrity_config_status(), headers={
        'cache-control': 'no-store', 'x-content-type-options': 'nosniff'})
