def get_token(client, email: str, password: str) -> str:
    resp = client.post(
        "/api/v1/auth/token",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_and_readiness(test_env):
    client = test_env["client"]
    r1 = client.get("/health")
    assert r1.status_code == 200
    assert r1.json() == {"status": "ok"}

    r2 = client.get("/health/ready")
    assert r2.status_code == 200
    body = r2.json()
    assert body["database"] == "ok"
    assert body["vector_store"]["status"] == "ok"
    assert body["status"] in {"ready", "degraded"}


def test_register_case_insensitive_duplicate_and_login(test_env):
    client = test_env["client"]
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "NewUser@Example.COM", "password": "Password123!", "full_name": "New User"},
    )
    assert r.status_code == 201
    assert r.json()["email"] == "newuser@example.com"
    assert r.json()["role"] == "user"

    # Mixed-case duplicate must return 409, not 500
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "newuser@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 409

    token = get_token(client, "NewUser@Example.com", "Password123!")
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "newuser@example.com"

    out = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert out.status_code == 200
    assert out.json()["success"] is True
