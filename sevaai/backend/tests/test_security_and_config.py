import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_weak_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(environment="production", secret_key="change-me", _env_file=None)

    with pytest.raises(ValidationError):
        Settings(environment="production", secret_key="too-short", _env_file=None)

    ok = Settings(
        environment="production",
        secret_key="a-very-strong-production-secret-key-32-chars",
        _env_file=None,
    )
    assert ok.environment == "production"


def test_security_headers_and_cors(test_env):
    client = test_env["client"]
    resp = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    # Disallowed origin must not get wildcard
    bad_origin = client.get("/health", headers={"Origin": "https://untrusted.example.com"})
    assert bad_origin.headers.get("access-control-allow-origin") != "*"


def test_deployment_model_config_consistency():
    import pathlib
    import re

    settings_default = Settings.model_fields["gemini_model"].default
    repo_root = pathlib.Path(__file__).resolve().parents[3]

    render_text = (repo_root / "render.yaml").read_text(encoding="utf-8")
    m_render = re.search(r"key:\s*GEMINI_MODEL\s*\n\s*value:\s*(\S+)", render_text)
    assert m_render, "GEMINI_MODEL missing from render.yaml"
    assert m_render.group(1) == settings_default

    env_ex_text = (repo_root / "sevaai" / "backend" / ".env.example").read_text(encoding="utf-8")
    m_env = re.search(r"^GEMINI_MODEL=(\S+)$", env_ex_text, re.MULTILINE)
    assert m_env, "GEMINI_MODEL missing from .env.example"
    assert m_env.group(1) == settings_default


def test_vercel_generate_config_local_and_production(tmp_path):
    import os
    import shutil
    import subprocess

    node_bin = shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js not installed")

    import pathlib

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    src_script = repo_root / "sevaai" / "frontend" / "generate-config.mjs"
    src_cfg = repo_root / "sevaai" / "frontend" / "config.js"
    work_dir = tmp_path / "frontend"
    work_dir.mkdir()
    shutil.copy2(src_script, work_dir / "generate-config.mjs")
    shutil.copy2(src_cfg, work_dir / "config.js")
    original_cfg = (work_dir / "config.js").read_text(encoding="utf-8")

    base_env = {k: v for k, v in os.environ.items() if k not in {"SEVAAI_API_BASE_URL", "VERCEL", "VERCEL_ENV", "NODE_ENV"}}

    # 1. Local dev without SEVAAI_API_BASE_URL succeeds and preserves config.js
    r_local = subprocess.run([node_bin, "generate-config.mjs"], cwd=work_dir, env=base_env, capture_output=True, text=True)
    assert r_local.returncode == 0, r_local.stderr
    assert (work_dir / "config.js").read_text(encoding="utf-8") == original_cfg

    # 2. Vercel production build without SEVAAI_API_BASE_URL fails
    r_missing = subprocess.run(
        [node_bin, "generate-config.mjs"],
        cwd=work_dir,
        env={**base_env, "VERCEL": "1", "VERCEL_ENV": "production"},
        capture_output=True,
        text=True,
    )
    assert r_missing.returncode != 0

    # 3. Production build with localhost or non-https fails
    for bad_url in ["http://localhost:8000/api/v1", "http://example.onrender.com/api/v1", "not-a-url"]:
        r_bad = subprocess.run(
            [node_bin, "generate-config.mjs"],
            cwd=work_dir,
            env={**base_env, "VERCEL": "1", "VERCEL_ENV": "production", "SEVAAI_API_BASE_URL": bad_url},
            capture_output=True,
            text=True,
        )
        assert r_bad.returncode != 0, f"Expected failure for {bad_url}"

    # 4. Production build with valid HTTPS URL generates config.js
    r_ok = subprocess.run(
        [node_bin, "generate-config.mjs"],
        cwd=work_dir,
        env={**base_env, "VERCEL": "1", "VERCEL_ENV": "production", "SEVAAI_API_BASE_URL": "https://sevaai-backend.onrender.com/api/v1/"},
        capture_output=True,
        text=True,
    )
    assert r_ok.returncode == 0, r_ok.stderr
    generated = (work_dir / "config.js").read_text(encoding="utf-8")
    assert "https://sevaai-backend.onrender.com/api/v1" in generated
