"""System health and platform capability response schemas (API_IMPLEMENTATION_SPEC §4.1)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

SUPPORTED_TELEMETRY_SOURCES: tuple[str, ...] = (
    "DETERMINISTIC_SIMULATION",
    "HISTORICAL_DEMO_DATASET",
    "LIVE_PROVIDER",
)


class HealthResponse(BaseModel):
    """Response payload for `GET /health`."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"] = "ok"
    db_connected: bool
    timestamp_utc: datetime


class CapabilitiesResponse(BaseModel):
    """Response payload for `GET /api/v1/meta/capabilities`."""

    model_config = ConfigDict(extra="forbid")

    api_version: Literal["v1"] = "v1"
    allow_raw_usage_payloads: bool
    metadata_only_default: bool
    tier2_guardrails_enabled: bool
    live_provider_enabled: bool
    supported_telemetry_sources: tuple[str, ...] = SUPPORTED_TELEMETRY_SOURCES
