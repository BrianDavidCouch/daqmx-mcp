from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ConfigError(ValueError):
    pass


def _default_recording_formats() -> list[Literal["tdms", "csv"]]:
    return ["tdms", "csv"]


class ServerConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    backend: Literal["mock", "local"] = "mock"
    allowed_devices: list[str] = Field(default_factory=lambda: ["MockDev1"])
    allowed_channels: list[str] = Field(
        default_factory=lambda: ["MockDev1/ai0", "MockDev1/ai1", "MockDev1/port0/line0", "MockDev1/port0/line1"]
    )
    output_enabled: bool = False
    allowed_output_channels: list[str] = Field(default_factory=list)
    maximum_sample_rate_hz: float = Field(default=10_000.0, gt=0)
    maximum_finite_samples: int = Field(default=100_000, gt=0)
    maximum_acquisition_duration_seconds: float = Field(default=30.0, gt=0)
    maximum_channels_per_request: int = Field(default=4, gt=0)
    maximum_mcp_response_samples: int = Field(default=20, ge=0, le=1000)
    minimum_analog_output_voltage: float = -5.0
    maximum_analog_output_voltage: float = 5.0
    analog_output_safe_state_voltage: float = 0.0
    digital_output_safe_state: bool = False
    maximum_output_sample_rate_hz: float = Field(default=10_000.0, gt=0)
    maximum_output_finite_samples: int = Field(default=10_000, gt=0)
    maximum_output_duration_seconds: float = Field(default=5.0, gt=0)
    maximum_output_hold_seconds: float = Field(default=1.0, gt=0)
    maximum_output_channels_per_request: int = Field(default=2, gt=0)
    minimum_waveform_samples_per_cycle: int = Field(default=10, ge=2)
    recording_directory: Path = Path("recordings")
    allowed_recording_formats: list[Literal["tdms", "csv"]] = Field(default_factory=_default_recording_formats)
    audit_log_location: Path = Path("logs/daqmx-mcp-audit.jsonl")
    audit_log_verbosity: Literal["minimal", "normal", "verbose"] = "normal"

    @model_validator(mode="after")
    def validate_allowlists(self) -> ServerConfig:
        if len(set(self.allowed_devices)) != len(self.allowed_devices):
            raise ValueError("allowed_devices contains duplicates")
        if len(set(self.allowed_channels)) != len(self.allowed_channels):
            raise ValueError("allowed_channels contains duplicates")
        if len(set(self.allowed_output_channels)) != len(self.allowed_output_channels):
            raise ValueError("allowed_output_channels contains duplicates")
        for channel in self.allowed_channels:
            if "/" not in channel or channel.split("/", 1)[0] not in self.allowed_devices:
                raise ValueError(f"allowed channel {channel!r} does not belong to an allowed device")
        for channel in self.allowed_output_channels:
            if "/" not in channel or channel.split("/", 1)[0] not in self.allowed_devices:
                raise ValueError(f"allowed output channel {channel!r} does not belong to an allowed device")
        if self.output_enabled and not self.allowed_output_channels:
            raise ValueError("output_enabled requires at least one allowed_output_channels entry")
        if self.minimum_analog_output_voltage >= self.maximum_analog_output_voltage:
            raise ValueError("minimum_analog_output_voltage must be less than maximum_analog_output_voltage")
        if not (
            self.minimum_analog_output_voltage
            <= self.analog_output_safe_state_voltage
            <= self.maximum_analog_output_voltage
        ):
            raise ValueError("analog_output_safe_state_voltage must be inside the configured output voltage bounds")
        if not self.allowed_recording_formats:
            raise ValueError("at least one recording format must be allowed")
        return self


_ENV_FIELDS = {
    "BACKEND": "backend",
    "ALLOWED_DEVICES": "allowed_devices",
    "ALLOWED_CHANNELS": "allowed_channels",
    "OUTPUT_ENABLED": "output_enabled",
    "ALLOWED_OUTPUT_CHANNELS": "allowed_output_channels",
    "MAXIMUM_SAMPLE_RATE_HZ": "maximum_sample_rate_hz",
    "MAXIMUM_FINITE_SAMPLES": "maximum_finite_samples",
    "MAXIMUM_ACQUISITION_DURATION_SECONDS": "maximum_acquisition_duration_seconds",
    "MAXIMUM_CHANNELS_PER_REQUEST": "maximum_channels_per_request",
    "MAXIMUM_MCP_RESPONSE_SAMPLES": "maximum_mcp_response_samples",
    "MINIMUM_ANALOG_OUTPUT_VOLTAGE": "minimum_analog_output_voltage",
    "MAXIMUM_ANALOG_OUTPUT_VOLTAGE": "maximum_analog_output_voltage",
    "ANALOG_OUTPUT_SAFE_STATE_VOLTAGE": "analog_output_safe_state_voltage",
    "DIGITAL_OUTPUT_SAFE_STATE": "digital_output_safe_state",
    "MAXIMUM_OUTPUT_SAMPLE_RATE_HZ": "maximum_output_sample_rate_hz",
    "MAXIMUM_OUTPUT_FINITE_SAMPLES": "maximum_output_finite_samples",
    "MAXIMUM_OUTPUT_DURATION_SECONDS": "maximum_output_duration_seconds",
    "MAXIMUM_OUTPUT_HOLD_SECONDS": "maximum_output_hold_seconds",
    "MAXIMUM_OUTPUT_CHANNELS_PER_REQUEST": "maximum_output_channels_per_request",
    "MINIMUM_WAVEFORM_SAMPLES_PER_CYCLE": "minimum_waveform_samples_per_cycle",
    "RECORDING_DIRECTORY": "recording_directory",
    "ALLOWED_RECORDING_FORMATS": "allowed_recording_formats",
    "AUDIT_LOG_LOCATION": "audit_log_location",
    "AUDIT_LOG_VERBOSITY": "audit_log_verbosity",
}


def _env_value(name: str, raw: str) -> Any:
    if name in {"allowed_devices", "allowed_channels", "allowed_output_channels", "allowed_recording_formats"}:
        value = json.loads(raw)
        if not isinstance(value, list):
            raise ConfigError(f"DAQMX_MCP_{name.upper()} must be a JSON array")
        return value
    if name in {
        "maximum_sample_rate_hz",
        "maximum_acquisition_duration_seconds",
        "minimum_analog_output_voltage",
        "maximum_analog_output_voltage",
        "analog_output_safe_state_voltage",
        "maximum_output_sample_rate_hz",
        "maximum_output_duration_seconds",
        "maximum_output_hold_seconds",
    }:
        return float(raw)
    if name in {
        "maximum_finite_samples",
        "maximum_channels_per_request",
        "maximum_mcp_response_samples",
        "maximum_output_finite_samples",
        "maximum_output_channels_per_request",
        "minimum_waveform_samples_per_cycle",
    }:
        return int(raw)
    if name in {"output_enabled", "digital_output_safe_state"}:
        normalized = raw.strip().lower()
        if normalized not in {"true", "false", "1", "0"}:
            raise ConfigError(f"DAQMX_MCP_{name.upper()} must be true or false")
        return normalized in {"true", "1"}
    return raw


def load_config(path: str | Path | None = None) -> ServerConfig:
    raw_path = path or os.getenv("DAQMX_MCP_CONFIG")
    selected = Path(raw_path) if raw_path is not None else None
    data: dict[str, Any] = {}
    base = Path.cwd()
    if selected:
        selected = selected.expanduser().resolve()
        base = selected.parent
        try:
            parsed = json.loads(selected.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigError(f"could not load configuration {selected}: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ConfigError("configuration root must be a JSON object")
        data.update(parsed)
    for suffix, field in _ENV_FIELDS.items():
        key = f"DAQMX_MCP_{suffix}"
        if key in os.environ:
            data[field] = _env_value(field, os.environ[key])
    try:
        config = ServerConfig.model_validate(data)
    except Exception as exc:
        raise ConfigError(f"unsafe or invalid configuration: {exc}") from exc
    updates: dict[str, Path] = {}
    for field in ("recording_directory", "audit_log_location"):
        value = getattr(config, field)
        updates[field] = (base / value).resolve() if not value.is_absolute() else value.resolve()
    return config.model_copy(update=updates)
