"""Exercise a running deployment with a fresh, isolated temporary workspace.

python scripts/smoke.py --base http://localhost:8000 --require-ready
The test account remains for audit; its workspace is removed after a successful run.
"""

import argparse
import secrets
import time
import httpx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base, timeout=20) as client:
        if args.require_ready:
            assert client.get("/ready").status_code == 200

        def call(method, path, data=None):
            response = client.request(method, "/api/v1" + path, json=data)
            assert response.is_success, (response.status_code, response.text)
            return response.json()

        def wait(job):
            for _ in range(90):
                result = call("GET", "/jobs/" + job["job_id"])
                if result["status"] == "COMPLETED":
                    return
                assert result["status"] != "FAILED", result["error"]
                time.sleep(1)
            raise AssertionError("Background job timed out")

        identity = secrets.token_hex(5)
        auth = call(
            "POST",
            "/auth/register",
            {
                "email": f"smoke-{identity}@example.com",
                "password": secrets.token_urlsafe(20),
                "full_name": "Smoke Test",
            },
        )
        client.headers["Authorization"] = "Bearer " + auth["access_token"]
        w = call("POST", "/workspaces", {"name": "Smoke test " + identity})
        p = call(
            "POST",
            "/projects",
            {
                "workspace_id": w["id"],
                "name": "Ремонт — Астана",
                "location": "Астана",
                "services": [
                    {"name": "Ремонт квартир", "keywords": ["ремонт", "бригад"]}
                ],
            },
        )
        call(
            "POST",
            "/automations",
            {
                "project_id": p["id"],
                "name": "Hot to mock CRM",
                "min_lead_score": 80,
                "temperature": "HOT",
            },
        )
        source = call(
            "POST",
            f"/projects/{p['id']}/sources",
            {"name": "Mock", "external_id": identity, "platform": "CUSTOM"},
        )
        wait(call("POST", f"/sources/{source['id']}/sync"))
        dashboard = call("GET", "/dashboard?workspace_id=" + w["id"])
        assert dashboard["processed_comments"] == 16
        assert dashboard["hot_leads"] > 0
        leads = call("GET", "/leads?workspace_id=" + w["id"])
        assert all(
            l["crm_external_id"] for l in leads["items"] if l["temperature"] == "HOT"
        )
        warm = next(l for l in leads["items"] if l["temperature"] == "WARM")
        wait(call("POST", f"/leads/{warm['id']}/send-to-crm"))
        assert call("GET", "/leads/" + warm["id"])["crm_external_id"]
        call(
            "PATCH",
            "/leads/" + warm["id"],
            {"status": "QUALIFIED", "notes": "Smoke test passed"},
        )
        wait(call("POST", f"/sources/{source['id']}/sync"))
        after = call("GET", "/dashboard?workspace_id=" + w["id"])
        assert (
            after["processed_comments"] == 16
            and after["total_leads"] == dashboard["total_leads"]
        )
        call("DELETE", "/workspaces/" + w["id"])
        call("POST", "/auth/logout")
        print(
            f"PASS: register, workspace, project, ingestion, 16 analyses, {dashboard['total_leads']} leads, automation, CRM, deduplication, cleanup"
        )


if __name__ == "__main__":
    main()
