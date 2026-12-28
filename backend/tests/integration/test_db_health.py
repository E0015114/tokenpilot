"""Live PostgreSQL 16 integration test for TP-001 `/health` endpoint."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.mark.integration
def test_health_endpoint_against_live_postgres() -> None:
    """Verify GET /health succeeds against the configured local PostgreSQL 16 container."""
    settings = Settings()
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db_connected"] is True
    assert "timestamp_utc" in body
