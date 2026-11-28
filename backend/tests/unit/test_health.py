import platform
"""Unit tests for Phase 1 health endpoints."""

from app.main import create_app
from fastapi.testclient import TestClient


def test_root_health_returns_ok() -> None:
    """Root /health endpoint should return status ok and service metadata."""
    client = TestClient(create_app())
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "DocuMind AI"
    assert payload["version"] == "0.1.0"
    assert payload["python_version"] == platform.python_version()


def test_api_v1_health_returns_ok() -> None:
    """Versioned /api/v1/health endpoint should return status ok."""
    client = TestClient(create_app())
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["environment"] == "development"

