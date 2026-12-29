import os

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_welcome():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to the Mini DevOps Simulation API"
    }


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["uptime_seconds"] >= 0
    assert body["APP_ENV"] == os.getenv("APP_ENV", "local")


def test_get_item():
    response = client.get("/items/1")
    assert response.status_code == 200
    assert response.json() == {
        "item_id": 1,
        "name": "Dummy Item 1",
        "description": "A sample item for the DevOps simulation",
    }


def test_get_item_rejects_zero():
    response = client.get("/items/0")
    assert response.status_code == 400
    assert response.json()["detail"] == "item_id must be greater than 0"
