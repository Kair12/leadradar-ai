from test_foundation import register


def setup_project(client, headers):
    w = client.post("/api/v1/workspaces", headers=headers, json={"name": "Studio"}).json()
    r = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "workspace_id": w["id"],
            "name": "Ремонт квартир",
            "location": "Астана",
            "services": [{"name": "Ремонт", "keywords": ["ремонт", "бригад"]}],
        },
    )
    assert r.status_code == 201, r.text
    return w, r.json()


def test_isolation_and_crud(client):
    owner = register(client)
    w, p = setup_project(client, owner)
    outsider = register(client, "other@example.com")
    assert client.get("/api/v1/projects", headers=outsider).json() == []
    assert client.get("/api/v1/projects/" + p["id"], headers=outsider).status_code == 404
    assert (
        client.patch(
            "/api/v1/workspaces/" + w["id"], headers=outsider, json={"name": "Stolen"}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/workspaces/" + w["id"] + "/members",
            headers=owner,
            json={"email": "other@example.com"},
        ).status_code
        == 201
    )
    assert client.get("/api/v1/projects/" + p["id"], headers=outsider).status_code == 200
    assert client.delete("/api/v1/projects/" + p["id"], headers=outsider).status_code == 403
    r = client.patch(
        "/api/v1/projects/" + p["id"],
        headers=owner,
        json={"name": "Updated", "services": [{"name": "Дизайн"}]},
    )
    assert r.json()["services"][0]["name"] == "Дизайн"
    assert client.delete("/api/v1/projects/" + p["id"], headers=owner).status_code == 200
    assert client.get("/api/v1/projects/" + p["id"], headers=owner).status_code == 404
