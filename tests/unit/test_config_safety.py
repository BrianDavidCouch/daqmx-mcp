import json

import pytest

from daqmx_mcp.config import ConfigError, ServerConfig, load_config
from daqmx_mcp.errors import DaqmxMcpError
from daqmx_mcp.models.domain import AnalogAcquisitionRequest, RecordingFormat
from daqmx_mcp.safety import SafetyPolicy


def test_config_rejects_channel_for_unallowed_device(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"allowed_devices": ["One"], "allowed_channels": ["Other/ai0"]}))
    with pytest.raises(ConfigError):
        load_config(path)


@pytest.mark.parametrize(
    "field,value",
    [
        ("sample_rate_hz", 10_001),
        ("sample_count", 100_001),
        ("duration_seconds", 31),
    ],
)
def test_analog_limits_reject(field, value):
    data = dict(device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=1000, sample_count=10)
    if field == "duration_seconds":
        data["sample_count"] = None
    data[field] = value
    with pytest.raises(DaqmxMcpError):
        SafetyPolicy(ServerConfig()).analog(AnalogAcquisitionRequest(**data))


def test_requires_exactly_one_finite_bound():
    request = AnalogAcquisitionRequest(device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=1000)
    with pytest.raises(DaqmxMcpError, match="exactly one"):
        SafetyPolicy(ServerConfig()).analog(request)


@pytest.mark.parametrize("filename", ["../escape", "/outside/a", "sub/a", ".."])
def test_recording_path_traversal_rejected(filename, tmp_path):
    config = ServerConfig(recording_directory=tmp_path)
    with pytest.raises(DaqmxMcpError):
        SafetyPolicy(config).recording_path(filename, RecordingFormat.CSV)


def test_duration_rounds_up_to_finite_samples():
    request = AnalogAcquisitionRequest(
        device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=3, duration_seconds=0.5
    )
    checked = SafetyPolicy(ServerConfig()).analog(request)
    assert checked.sample_count == 2
    assert checked.duration_seconds == pytest.approx(2 / 3)
