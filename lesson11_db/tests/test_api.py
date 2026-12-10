from fastapi.testclient import TestClient

from app.main import app


def test_full_flow() -> None:
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}

        r = client.post("/tasks", json={"title": "写周报", "priority": 2})
        assert r.status_code == 201
        body = r.json()
        assert body["id"] == 1
        assert body["status"] == "todo"

        assert client.get("/tasks/1").status_code == 200

        r = client.put("/tasks/1/status", json={"status": "done"})
        assert r.status_code == 200

        r = client.put("/tasks/1/status", json={"status": "todo"})
        assert r.status_code == 409
        assert r.json()["code"] == "invalid_transition"

        r = client.get("/tasks/99")
        assert r.status_code == 404


def test_validation() -> None:
    with TestClient(app) as client:
        r = client.post("/tasks", json={"title": "", "priority": 9})
        assert r.status_code == 422
        detail = r.json()["detail"]
        assert {err["loc"][-1] for err in detail} == {"title", "priority"}


def test_pagination() -> None:
    with TestClient(app) as client:
        for i in range(5):
            client.post("/tasks", json={"title": f"t{i}"})
        r = client.get("/tasks", params={"limit": 2, "offset": 0})
        assert len(r.json()["items"]) == 2
