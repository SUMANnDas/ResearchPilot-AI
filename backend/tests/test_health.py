"""Smoke tests for FastAPI health and root endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "ResearchPilot AI"
    assert body["tagline"] == "Intelligent Research. Reliable Evidence."


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "integrations" in body
    assert "limits" in body
    assert body["limits"]["max_retrieval_retries"] == 2
