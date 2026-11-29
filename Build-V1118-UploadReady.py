#!/usr/bin/env python3
"""GarminAI Public v1.1.18: offline, fail-closed delta packager.

Usage (Windows):
  py -3 Build-V1118-UploadReady.py --repo-zip "C:\\Downloads\\garminai-main.zip"

The repo ZIP must be downloaded MANUALLY by the operator from their own GitHub.
This builder NEVER contacts GitHub, Garmin, Render, Neon or Cloudflare. It reads
only the explicitly supplied local ZIP and creates a separate upload ZIP. It
never updates or overwrites any file inside the user's repository.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import sys
import zipfile
from pathlib import Path

BASE = "1.1.17"
TARGET = "1.1.18"
OUT_NAME = "GarminAI-Public-v1.1.18-GitHub-Upload-Ready-Delta.zip"
SEED_FILES = (
    "public/garminai_public/garmin_release_gate_v1118.py",
    "public/tests/test_garmin_release_gate_v1118.py",
    "public/garminai_public/garmin_release_gate_http_v1118.py",
    "public/tests/test_garmin_release_gate_http_v1118.py",
)
CI_PATH = ".github/workflows/v1114-offline-ci.yml"
CONTINUITY_PATH = "public/docs/PROJECT_CONTINUITY_SR.md"
HTTP_PATH = "public/garminai_public/http_server.py"
MCP_PATH = "public/garminai_public/mcp_oauth_demo.py"
MCP_TEST_PATH = "public/tests/test_mcp_stabilization_v092.py"
VERSION_TESTS = (
    "public/tests/test_auth_staging_v0843.py",
    "public/tests/test_garmin_edge_lab_v115.py",
    "public/tests/test_neon_auth_v083.py",
    "public/tests/test_oauth_ui_v086.py",
    "public/tests/test_garmin_sender_evidence_v1114.py",
    "public/tests/test_garmin_sender_trust_v1113.py",
    "public/tests/test_garmin_operational_readiness_v1112.py",
    "public/tests/test_garmin_ack_lab_v1115.py",
    "public/tests/test_garmin_ingress_threat_model_v1116.py",
    "public/tests/test_garmin_production_lock_v1117.py",
)
SOURCE_INPUTS = (
    HTTP_PATH, MCP_PATH, CI_PATH, CONTINUITY_PATH,
    MCP_TEST_PATH, *VERSION_TESTS,
    "public/garminai_public/garmin_http_staging.py",
    "public/garminai_public/garmin_production_lock_v1117.py",
)


def replace_one(source: str, old: str, new: str, purpose: str) -> str:
    hits = source.count(old)
    if hits != 1:
        raise ValueError(f"SAFETY STOP: {purpose}: expected 1 anchor, found {hits}")
    return source.replace(old, new, 1)


def read_local_repo_zip(filename: Path) -> dict[str, str]:
    if not filename.exists():
        raise FileNotFoundError(f"Repository ZIP not found: {filename}")
    required = set(SOURCE_INPUTS)
    with zipfile.ZipFile(filename) as z:
        keys = set(z.namelist())
        candidates = [s[:-len(HTTP_PATH)] for s in keys if s.endswith(HTTP_PATH)]
        if len(candidates) != 1:
            raise ValueError("SAFETY STOP: ZIP must contain exactly one project http_server.py")
        prefix = candidates[0]
        if not required.issubset({s[len(prefix):] for s in keys if s.startswith(prefix)}):
            missing = sorted(required - {s[len(prefix):] for s in keys if s.startswith(prefix)})
            raise ValueError("SAFETY STOP: missing expected project files: " + ", ".join(missing))
        files = {}
        for path in required:
            obj = z.getinfo(prefix + path)
            if obj.file_size > 1_000_000:
                raise ValueError("SAFETY STOP: unexpectedly large source " + path)
            files[path] = z.read(obj).decode("utf-8-sig")
        return files


def patch_sources(src: dict[str, str], seed_dir: Path) -> dict[str, str]:
    gate_path = seed_dir / "public/garminai_public/garmin_release_gate_v1118.py"
    spec = importlib.util.spec_from_file_location("_v1118_offline_gate_builder", gate_path)
    if spec is None or spec.loader is None:
        raise ValueError("SAFETY STOP: unable to load packaged offline safety gate")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    FILES, inspect_sources = module.FILES, module.inspect_sources

    gate = inspect_sources({path: src[path] for path in FILES})
    if gate["status"] != "STATIC_GATE_PASS":
        raise ValueError("SAFETY STOP: v1.1.17 release invariants not met: " + ", ".join(gate["error_codes"]))

    http = src[HTTP_PATH]
    if http.count('"version":"1.1.17"') != 2:
        raise ValueError("SAFETY STOP: expected exactly two v1.1.17 HTTP version literals")
    http = replace_one(http, "GarminAI Public v1.1.17:", "GarminAI Public v1.1.18:", "HTTP document version")
    http = replace_one(
        http,
        "from .garmin_production_lock_v1117 import GarminPushLockdown, public_lockdown_status",
        "from .garmin_production_lock_v1117 import GarminPushLockdown, public_lockdown_status\n"
        "from .garmin_release_gate_http_v1118 import public_release_gate_status, require_release_gate_pass",
        "HTTP import",
    )
    http = replace_one(
        http,
        "async def lifespan(_app):\n",
        "async def lifespan(_app):\n    require_release_gate_pass()\n",
        "fail-closed ASGI startup gate",
    )
    http = replace_one(
        http,
        'Route("/garmin/ingress/production-lock", public_lockdown_status),',
        'Route("/garmin/ingress/production-lock", public_lockdown_status), '
        'Route("/garmin/ingress/release-gate", public_release_gate_status),',
        "read-only HTTP route",
    )
    http = http.replace('"version":"1.1.17"', '"version":"1.1.18"')

    mcp = src[MCP_PATH]
    if "def get_garmin_release_security_gate(" in mcp:
        raise ValueError("SAFETY STOP: new MCP tool already present in repository")
    functions = ast.parse(mcp).body
    registered = [f for f in functions if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                  and any("staging_mcp.tool" in ast.unparse(x) for x in f.decorator_list)]
    if len(registered) != 21 or sum(f.name == "get_garmin_production_lockdown" for f in registered) != 1:
        raise ValueError(f"SAFETY STOP: expected 21 existing staging MCP tools, found {len(registered)}")
    mcp = mcp.rstrip() + '''\n\n\n@staging_mcp.tool()\ndef get_garmin_release_security_gate(ctx: Context) -> dict:\n    """READ ONLY v1.1.18 source policy gate for the current local checkout.\n\n    Requires a verified principal. Does not authenticate Garmin sender, read\n    customer activities or access Neon, D1, Garmin, network or external URLs.\n    """\n    from .garmin_release_gate_http_v1118 import release_gate_from_context\n    return release_gate_from_context(ctx)\n'''

    out: dict[str, str] = {HTTP_PATH: http, MCP_PATH: mcp}
    for path in SEED_FILES:
        full = seed_dir / path
        if not full.is_file():
            raise ValueError("SAFETY STOP: missing packaged source: " + path)
        out[path] = full.read_text(encoding="utf-8")

    out[MCP_TEST_PATH] = replace_one(
        src[MCP_TEST_PATH],
        "'get_garmin_production_lockdown'",
        "'get_garmin_production_lockdown','get_garmin_release_security_gate'",
        "expected MCP tool list",
    )
    for path in VERSION_TESTS:
        source = src[path]
        if path.endswith("test_neon_auth_v083.py"):
            out[path] = replace_one(source, "1.1.17", "1.1.18", "Neon HTTP assertion")
        else:
            out[path] = replace_one(source, '"version":"1.1.17"',
                                    '"version":"1.1.18"', path)

    workflow = src[CI_PATH]
    workflow = replace_one(workflow, "GarminAI v1.1.17 offline regression",
                           "GarminAI v1.1.18 offline regression", "CI name")
    workflow = replace_one(workflow, "on:\n  pull_request:",
                           "on:\n  push:\n    branches: [main]\n    paths:\n      - 'public/**'\n      - '.github/workflows/v1114-offline-ci.yml'\n  pull_request:",
                           "CI push trigger for manual upload to main")
    out[CI_PATH] = workflow

    historic = src[CONTINUITY_PATH]
    acceptable_headers = (
        "# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.17 (CLOUD + MCP READ-ONLY POTVRĐENO)",
        "# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.17 (KOD NA PREGLEDNOJ GRANI)",
    )
    if not historic.startswith(acceptable_headers):
        raise ValueError("SAFETY STOP: canonical continuity header unexpected")
    new_intro = (seed_dir / "V1118_CONTINUITY_HEAD_SR.md").read_text(encoding="utf-8")
    out[CONTINUITY_PATH] = new_intro + "\n\n---\n\n## Istorijski dosije do v1.1.17\n\n" + historic
    out["public/docs/V1118_RELEASE_SECURITY_GATE_SR.md"] = (seed_dir / "public/docs/V1118_RELEASE_SECURITY_GATE_SR.md").read_text(encoding="utf-8")
    out["V1118_START_HERE_SR.md"] = (seed_dir / "V1118_START_HERE_RELEASE_SR.md").read_text(encoding="utf-8")

    # Confirm the completed code still meets the exact same CI release policy.
    source_state = dict(src)
    source_state.update(out)
    report = inspect_sources({path: source_state[path] for path in FILES})
    if report["status"] != "STATIC_GATE_PASS":
        raise ValueError("SAFETY STOP: patched code fails safety invariants: " + ", ".join(report["error_codes"]))
    if http.count('"version":"1.1.18"') != 2:
        raise ValueError("SAFETY STOP: HTTP version postcondition failed")
    if 'def get_garmin_release_security_gate(ctx: Context)' not in mcp:
        raise ValueError("SAFETY STOP: 22nd MCP tool not wired")
    if 'Route("/garmin/ingress/release-gate", public_release_gate_status)' not in http:
        raise ValueError("SAFETY STOP: new GET route not wired")
    for path, text in out.items():
        if path.endswith(".py"):
            ast.parse(text, filename=path)
    return out


def write_delta(output: Path, files: dict[str, str]) -> None:
    hashes = {path: hashlib.sha256(content.encode("utf-8")).hexdigest()
              for path, content in sorted(files.items())}
    manifest = {
        "project": "GarminAI Public",
        "version": "1.1.18",
        "status": "UPLOAD_READY_UNDEPLOYED_CI_PENDING",
        "last_confirmed_cloud_mcp_version": "1.1.17",
        "feature": "OFFLINE_RELEASE_SECURITY_GATE_HTTP_MCP_AND_PUSH_CI",
        "new_mcp_tool": "get_garmin_release_security_gate",
        "expected_mcp_tool_count": 22,
        "new_public_route": "GET /garmin/ingress/release-gate",
        "new_garmin_live_push_routes": 0,
        "production_readiness": "BLOCKED",
        "sender_evidence_gates_verified": 0,
        "live_garmin_push_enabled": False,
        "real_garmin_activities_used": False,
        "ai_data_sharing_enabled": False,
        "automatic_retry_enabled": False,
        "new_neon_migration_required": False,
        "new_cloudflare_worker_deploy_required": False,
        "extra_cost_eur": 0,
        "repo_source": "MANUALLY_DOWNLOADED_LOCAL_ZIP_ONLY",
        "github_accessed_by_builder": False,
        "full_repo_ci_ran": False,
        "checksums_sha256": hashes,
    }
    files = dict(files)
    files["V1118_MANIFEST.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if len(files) >= 100:
        raise ValueError(f"SAFETY STOP: {len(files)} upload files exceeds manual web limit")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path, content in sorted(files.items()):
            z.writestr(path, content.encode("utf-8"))
    print("PASS: complete v1.1.18 manual GitHub-upload ZIP generated")
    print("FILE_COUNT:", len(files))
    print("OFFLINE_SOURCE_GATE: STATIC_GATE_PASS")
    print("ZIP:", output.resolve())
    print("NO_GITHUB_ACCESS, NO_REMOTE_WRITES, NO_GARMIN_DATA")


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline GarminAI v1.1.18 upload delta builder (no GitHub access)")
    ap.add_argument("--repo-zip", type=Path, required=True, help="Local ZIP manually downloaded from your GitHub repository")
    ap.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / OUT_NAME)
    args = ap.parse_args()
    try:
        base = Path(__file__).resolve().parent
        if args.output.resolve() == args.repo_zip.resolve():
            raise ValueError("SAFETY STOP: output cannot overwrite the repo ZIP")
        sources = read_local_repo_zip(args.repo_zip)
        result = patch_sources(sources, base)
        write_delta(args.output, result)
        return 0
    except (ValueError, FileNotFoundError, zipfile.BadZipFile, UnicodeError, OSError, SyntaxError) as exc:
        print("STOP:", str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
