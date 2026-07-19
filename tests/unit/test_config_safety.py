import json

import pytest
from pydantic import ValidationError

from daqmx_mcp.config import ConfigError, ServerConfig, load_config
from daqmx_mcp.errors import DaqmxMcpError
from daqmx_mcp.models.domain import (
    AnalogAcquisitionRequest,
    AnalogStaticOutputRequest,
    AnalogWaveformChannel,
    AnalogWaveformOutputRequest,
    DigitalOutputRequest,
    RecordingFormat,
)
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


def output_config(**updates):
    return ServerConfig(
        output_enabled=True,
        allowed_output_channels=["MockDev1/ao0", "MockDev1/port1/line0"],
        **updates,
    )


def test_output_configuration_fails_closed_without_allowlist():
    with pytest.raises(ValueError, match="allowed_output_channels"):
        ServerConfig(output_enabled=True)


@pytest.mark.parametrize(
    "output_request,code",
    [
        (
            AnalogStaticOutputRequest(
                device="MockDev1", values={"MockDev1/ao0": 1.0}, hold_seconds=0.1, confirm_output=False
            ),
            "OUTPUT_CONFIRMATION_REQUIRED",
        ),
        (
            AnalogStaticOutputRequest(
                device="MockDev1", values={"MockDev1/ao1": 1.0}, hold_seconds=0.1, confirm_output=True
            ),
            "OUTPUT_CHANNEL_NOT_ALLOWED",
        ),
        (
            AnalogStaticOutputRequest(
                device="MockDev1", values={"MockDev1/ao0": 5.1}, hold_seconds=0.1, confirm_output=True
            ),
            "OUTPUT_VOLTAGE_LIMIT",
        ),
        (
            AnalogStaticOutputRequest(
                device="MockDev1", values={"MockDev1/ao0": 1.0}, hold_seconds=1.1, confirm_output=True
            ),
            "OUTPUT_HOLD_LIMIT",
        ),
    ],
)
def test_static_output_safety_rejections(output_request, code):
    with pytest.raises(DaqmxMcpError) as captured:
        SafetyPolicy(output_config()).analog_static_output(output_request)
    assert captured.value.info.code == code


@pytest.mark.parametrize(
    "output_request,code",
    [
        (
            AnalogWaveformOutputRequest(
                device="MockDev1",
                waveforms=[AnalogWaveformChannel(channel="MockDev1/ao0", amplitude_voltage=1.0, frequency_hz=20.0)],
                sample_rate_hz=100.0,
                sample_count=20,
                confirm_output=True,
            ),
            "WAVEFORM_RESOLUTION_LIMIT",
        ),
        (
            AnalogWaveformOutputRequest(
                device="MockDev1",
                waveforms=[
                    AnalogWaveformChannel(
                        channel="MockDev1/ao0", amplitude_voltage=4.0, offset_voltage=2.0, frequency_hz=5.0
                    )
                ],
                sample_rate_hz=100.0,
                sample_count=20,
                confirm_output=True,
            ),
            "OUTPUT_VOLTAGE_LIMIT",
        ),
        (
            AnalogWaveformOutputRequest(
                device="MockDev1",
                waveforms=[AnalogWaveformChannel(channel="MockDev1/ao0", amplitude_voltage=1.0, frequency_hz=5.0)],
                sample_rate_hz=100.0,
                sample_count=20,
                duration_seconds=0.2,
                confirm_output=True,
            ),
            "FINITE_OUTPUT_BOUND_REQUIRED",
        ),
    ],
)
def test_waveform_output_safety_rejections(output_request, code):
    with pytest.raises(DaqmxMcpError) as captured:
        SafetyPolicy(output_config()).analog_waveform_output(output_request)
    assert captured.value.info.code == code


def test_digital_output_requires_allowlist_and_confirmation():
    policy = SafetyPolicy(output_config())
    with pytest.raises(DaqmxMcpError) as captured:
        policy.digital_output(
            DigitalOutputRequest(
                device="MockDev1",
                states={"MockDev1/port1/line0": True},
                hold_seconds=0.1,
                confirm_output=False,
            )
        )
    assert captured.value.info.code == "OUTPUT_CONFIRMATION_REQUIRED"


@pytest.mark.parametrize(
    "model,arguments",
    [
        (
            AnalogStaticOutputRequest,
            {
                "device": "MockDev1",
                "values": {"MockDev1/ao0": "1.5"},
                "hold_seconds": 0.1,
                "confirm_output": True,
            },
        ),
        (
            AnalogStaticOutputRequest,
            {
                "device": "MockDev1",
                "values": {"MockDev1/ao0": 1.5},
                "hold_seconds": 0.1,
                "confirm_output": "true",
            },
        ),
        (
            DigitalOutputRequest,
            {
                "device": "MockDev1",
                "states": {"MockDev1/port1/line0": "false"},
                "hold_seconds": 0.1,
                "confirm_output": True,
            },
        ),
    ],
)
def test_output_models_reject_string_coercion(model, arguments):
    with pytest.raises(ValidationError):
        model.model_validate(arguments)
