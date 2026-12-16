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
