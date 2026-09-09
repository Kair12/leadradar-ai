def register(client, email="owner@example.com"):
    result = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "TestPassword123!", "full_name": "Owner"},
    )
    assert result.status_code == 201, result.text
    return {"Authorization": "Bearer " + result.json()["access_token"]}


def test_auth_flow(client):
    headers = register(client)
    assert client.get("/api/v1/auth/me", headers=headers).json()["email"] == "owner@example.com"
    old = client.cookies.get("refresh_token")
    assert client.post("/api/v1/auth/refresh").status_code == 200
    assert (
        client.post("/api/v1/auth/refresh", headers={"cookie": "refresh_token=" + old}).status_code
        == 401
    )
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.post("/api/v1/auth/refresh").status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "owner@example.com", "password": "wrong"}
        ).status_code
        == 401
    )
    assert client.get("/api/v1/auth/me").status_code == 401


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
