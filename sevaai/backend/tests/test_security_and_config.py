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
