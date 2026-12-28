"""Unit and contract tests for TP-001 backend bootstrap, safe defaults, logging, and endpoints."""

import json
from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.core.logging import configure_logging, get_logger
from app.main import create_app


def _make_healthy_mock_engine() -> Engine:
    """Return an in-memory engine solely for exercising `/health` SELECT 1 in unit tests."""
    return create_engine("sqlite+pysqlite:///:memory:")


def _make_failing_mock_engine() -> MagicMock:
    engine = MagicMock(spec=Engine)
    engine.connect.side_effect = OperationalError(
        statement="SELECT 1",
        params={},
        orig=Exception("secret-password-in-dsn-must-not-leak"),
    )
    return engine


def test_settings_safe_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default configuration enforces metadata-only, Tier 1 only, and zero paid API keys."""
    for env_var in (
        "APP_ENV",
        "LOG_LEVEL",
        "DATABASE_URL",
        "CORS_ORIGINS",
        "ALLOW_RAW_USAGE_PAYLOADS",
        "ENABLE_TIER2_GUARDRAILS",
        "ENABLE_LIVE_PROVIDER",
        "LIVE_PROVIDER_API_KEY",
    ):
        monkeypatch.delenv(env_var, raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_env == "local_demo"
    assert settings.log_level == "INFO"
    assert settings.cors_origins_list == ["http://localhost:5173"]
    assert settings.allow_raw_usage_payloads is False
    assert settings.enable_tier2_guardrails is False
    assert settings.enable_live_provider is False
    assert settings.live_provider_api_key is None


def test_settings_empty_api_key_normalizes_to_none() -> None:
    """Blank LIVE_PROVIDER_API_KEY from `.env.example` normalizes cleanly to None."""
    settings = Settings(
        _env_file=None,
        live_provider_api_key="",
        cors_origins="http://localhost:5173, http://127.0.0.1:5173",
        log_level="debug",
    )

    assert settings.live_provider_api_key is None
    assert settings.log_level == "DEBUG"
    assert settings.cors_origins_list == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_capabilities_endpoint_reports_safe_defaults() -> None:
    """GET /api/v1/meta/capabilities returns documented contract and safe defaults."""
    settings = Settings(_env_file=None)
    engine = _make_healthy_mock_engine()
    try:
        app = create_app(settings=settings, db_engine=engine)
        with TestClient(app) as client:
            response = client.get("/api/v1/meta/capabilities")
    finally:
        engine.dispose()

    assert response.status_code == 200
    payload = response.json()
    assert payload == {
        "api_version": "v1",
        "allow_raw_usage_payloads": False,
        "metadata_only_default": True,
        "tier2_guardrails_enabled": False,
        "live_provider_enabled": False,
        "supported_telemetry_sources": [
            "DETERMINISTIC_SIMULATION",
            "HISTORICAL_DEMO_DATASET",
            "LIVE_PROVIDER",
        ],
    }
    assert "live_provider_api_key" not in payload
    assert "database_url" not in payload


def test_health_endpoint_ok_when_db_reachable() -> None:
    """GET /health returns 200 OK with db_connected=True and UTC timestamp."""
    settings = Settings(_env_file=None)
    engine = _make_healthy_mock_engine()
    try:
        app = create_app(settings=settings, db_engine=engine)
        with TestClient(app) as client:
            response = client.get("/health")
    finally:
        engine.dispose()

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db_connected"] is True
    parsed_ts = datetime.fromisoformat(body["timestamp_utc"])
    assert parsed_ts.tzinfo is not None


def test_health_endpoint_returns_500_without_leaking_dsn_on_db_failure() -> None:
    """GET /health returns 500 INTERNAL_ERROR and never leaks database credentials."""
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://tokenpilot:supersecret@localhost:5432/tokenpilot",
    )
    failing_engine = _make_failing_mock_engine()
    app = create_app(settings=settings, db_engine=failing_engine)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 500
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == 500
    assert body["error_code"] == "INTERNAL_ERROR"
    assert body["instance"] == "/health"
    raw_text = response.text
    assert "supersecret" not in raw_text
    assert "secret-password-in-dsn-must-not-leak" not in raw_text
    assert "postgresql" not in raw_text


def test_cors_allows_configured_local_origin_and_blocks_unknown_origin() -> None:
    """CORS middleware restricts access strictly to configured localhost origins."""
    settings = Settings(_env_file=None, cors_origins="http://localhost:5173")
    engine = _make_healthy_mock_engine()
    try:
        app = create_app(settings=settings, db_engine=engine)
        with TestClient(app) as client:
            allowed = client.get(
                "/api/v1/meta/capabilities",
                headers={"Origin": "http://localhost:5173"},
            )
            disallowed = client.get(
                "/api/v1/meta/capabilities",
                headers={"Origin": "https://untrusted.example.com"},
            )
    finally:
        engine.dispose()

    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in disallowed.headers


def test_structured_logging_redacts_secrets_and_raw_payloads(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """structlog emits JSON and redacts credentials, DSNs, and raw prompt/response fields."""
    configure_logging("INFO")
    log = get_logger("test.privacy")
    log.info(
        "privacy_check",
        api_key="sk-live-secret-123",
        database_url="postgresql+psycopg://u:pw@localhost:5432/db",
        prompt_text="confidential customer ticket",
        response_text="confidential answer",
        safe_field="visible_metadata",
    )

    captured = capsys.readouterr().out.strip().splitlines()
    assert captured
    record = json.loads(captured[-1])
    assert record["event"] == "privacy_check"
    assert record["safe_field"] == "visible_metadata"
    assert record["api_key"] == "[REDACTED]"
    assert record["database_url"] == "[REDACTED]"
    assert record["prompt_text"] == "[REDACTED]"
    assert record["response_text"] == "[REDACTED]"
    assert "sk-live-secret-123" not in captured[-1]
    assert "confidential customer ticket" not in captured[-1]


def test_app_startup_and_health_failure_emit_valid_json_logs(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Module-level loggers in app.main and app.db.session emit JSON and never leak DSNs."""
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://tokenpilot:topsecret@localhost:5432/tokenpilot",
    )
    app = create_app(settings=settings, db_engine=_make_failing_mock_engine())

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 500
    lines = [line for line in capsys.readouterr().out.strip().splitlines() if line.strip()]
    json_lines = [line for line in lines if line.startswith("{")]
    assert len(json_lines) >= 3
    parsed = [json.loads(line) for line in json_lines]
    events = [entry["event"] for entry in parsed]
    assert "tokenpilot_backend_starting" in events
    assert "database_health_check_failed" in events
    assert "tokenpilot_backend_stopped" in events
    assert all("timestamp" in entry and "level" in entry and "module" in entry for entry in parsed)
    joined = "\n".join(lines)
    assert "topsecret" not in joined
    assert "secret-password-in-dsn-must-not-leak" not in joined
