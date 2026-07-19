from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

import pytest
from nptdms import TdmsFile

from daqmx_mcp.backends import LocalDaqmxBackend
from daqmx_mcp.config import ServerConfig
from daqmx_mcp.models.domain import (
    AnalogAcquisitionRequest,
    AnalogStaticOutputRequest,
    AnalogWaveformChannel,
    AnalogWaveformOutputRequest,
    DigitalOutputRequest,
    DigitalReadRequest,
    TerminalConfiguration,
)
from daqmx_mcp.server import create_server


@dataclass(frozen=True)
class LocalTestTarget:
    device: str
    ai_channel: str
    di_line: str
    ao_channel: str
    do_line: str
    minimum_voltage: float
    maximum_voltage: float
    trigger_source: str | None


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def local_target() -> LocalTestTarget:
    if os.getenv("DAQMX_MCP_RUN_HARDWARE_TESTS") != "1":
        pytest.skip("set DAQMX_MCP_RUN_HARDWARE_TESTS=1 for explicit hardware/simulated-device testing")

    required = {
        "device": os.getenv("DAQMX_MCP_TEST_DEVICE"),
        "ai_channel": os.getenv("DAQMX_MCP_TEST_AI_CHANNEL"),
        "di_line": os.getenv("DAQMX_MCP_TEST_DI_LINE"),
        "ao_channel": os.getenv("DAQMX_MCP_TEST_AO_CHANNEL"),
        "do_line": os.getenv("DAQMX_MCP_TEST_DO_LINE"),
        "minimum_voltage": os.getenv("DAQMX_MCP_TEST_MIN_VOLTAGE"),
        "maximum_voltage": os.getenv("DAQMX_MCP_TEST_MAX_VOLTAGE"),
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        pytest.fail(f"explicit local test run is missing environment values: {', '.join(missing)}")

    return LocalTestTarget(
        device=str(required["device"]),
        ai_channel=str(required["ai_channel"]),
        di_line=str(required["di_line"]),
        ao_channel=str(required["ao_channel"]),
        do_line=str(required["do_line"]),
        minimum_voltage=float(str(required["minimum_voltage"])),
        maximum_voltage=float(str(required["maximum_voltage"])),
        trigger_source=os.getenv("DAQMX_MCP_TEST_TRIGGER_SOURCE"),
    )


@pytest.fixture(scope="module")
def local_backend(local_target: LocalTestTarget) -> LocalDaqmxBackend:
    backend = LocalDaqmxBackend()
    status = backend.status()
    assert status.available, status.detail
    return backend


def _config(target: LocalTestTarget, output: Path) -> ServerConfig:
    return ServerConfig(
        backend="local",
        allowed_devices=[target.device],
        allowed_channels=[target.ai_channel, target.di_line],
        output_enabled=True,
        allowed_output_channels=[target.ao_channel, target.do_line],
        maximum_sample_rate_hz=10_000,
        maximum_finite_samples=10_000,
        maximum_acquisition_duration_seconds=5,
        maximum_channels_per_request=2,
        maximum_mcp_response_samples=4,
        recording_directory=output / "records",
        audit_log_location=output / "audit.jsonl",
    )


def _analog_request(target: LocalTestTarget, *, trigger_source: str | None = None) -> AnalogAcquisitionRequest:
    return AnalogAcquisitionRequest(
        device=target.device,
        channels=[target.ai_channel],
        sample_rate_hz=1_000,
        sample_count=10,
        minimum_voltage=target.minimum_voltage,
        maximum_voltage=target.maximum_voltage,
        terminal_configuration=TerminalConfiguration.DIFFERENTIAL,
        trigger_source=trigger_source,
    )


@pytest.mark.hardware
def test_local_driver_discovers_the_explicit_simulated_device(
    local_target: LocalTestTarget, local_backend: LocalDaqmxBackend
) -> None:
    devices = {device.name: device for device in local_backend.list_devices()}
    assert local_target.device in devices
    if os.getenv("DAQMX_MCP_TEST_REQUIRE_SIMULATED", "1") == "1":
        assert devices[local_target.device].is_simulated, (
            f"{local_target.device} is not reported as simulated; set "
            "DAQMX_MCP_TEST_REQUIRE_SIMULATED=0 only for an intentionally reviewed physical-device run"
        )

    details = local_backend.get_device_details(local_target.device)
    assert details.analog_input_channels > 0
    assert details.digital_input_lines > 0
    assert details.analog_output_channels > 0
    assert details.digital_output_lines > 0
    assert details.max_analog_output_rate_hz and details.max_analog_output_rate_hz > 0
    assert any(
        item.minimum_voltage <= -1 and item.maximum_voltage >= 1
        for item in details.supported_analog_output_voltage_ranges
    )
    assert any(
        item.minimum_voltage == local_target.minimum_voltage and item.maximum_voltage == local_target.maximum_voltage
        for item in details.supported_analog_voltage_ranges
    )
    channels = {channel.name for channel in local_backend.list_physical_channels(local_target.device)}
    assert local_target.ai_channel in channels
    assert local_target.di_line in channels
    assert local_target.ao_channel in channels
    assert local_target.do_line in channels
    ai_channel = next(
        channel
        for channel in local_backend.list_physical_channels(local_target.device)
        if channel.name == local_target.ai_channel
    )
    assert TerminalConfiguration.DIFFERENTIAL in ai_channel.supported_terminal_configurations


@pytest.mark.hardware
def test_direct_local_transactions_and_self_test(
    local_target: LocalTestTarget, local_backend: LocalDaqmxBackend
) -> None:
    assert "without an error" in local_backend.self_test_device(local_target.device)

    analog = local_backend.acquire_analog(_analog_request(local_target))
    assert analog.sample_count_per_channel == 10
    assert len(analog.values[local_target.ai_channel]) == 10

    digital = local_backend.read_digital(DigitalReadRequest(device=local_target.device, lines=[local_target.di_line]))
    assert set(digital) == {local_target.di_line}
    assert isinstance(digital[local_target.di_line], bool)

    static_output = local_backend.write_analog_static(
        AnalogStaticOutputRequest(
            device=local_target.device,
            values={local_target.ao_channel: 0.5},
            hold_seconds=0.01,
            confirm_output=True,
        ),
        0.0,
    )
    assert static_output.safe_state_restored is True

    waveform_request = AnalogWaveformOutputRequest(
        device=local_target.device,
        waveforms=[AnalogWaveformChannel(channel=local_target.ao_channel, amplitude_voltage=1.0, frequency_hz=5.0)],
        sample_rate_hz=100.0,
        sample_count=20,
        duration_seconds=0.2,
        confirm_output=True,
    )
    waveform_values = {
        local_target.ao_channel: [float(index % 2) * 0.5 for index in range(int(waveform_request.sample_count or 0))]
    }
    waveform_output = local_backend.generate_analog(waveform_request, waveform_values, 0.0)
    assert waveform_output.safe_state_restored is True

    digital_output = local_backend.write_digital(
        DigitalOutputRequest(
            device=local_target.device,
            states={local_target.do_line: True},
            hold_seconds=0.01,
            confirm_output=True,
        ),
        False,
    )
    assert digital_output.safe_state_restored is True

    retry = local_backend.acquire_analog(_analog_request(local_target))
    assert retry.sample_count_per_channel == 10


@pytest.mark.hardware
def test_task_is_usable_after_triggered_transaction(
    local_target: LocalTestTarget, local_backend: LocalDaqmxBackend
) -> None:
    if not local_target.trigger_source:
        pytest.skip("set DAQMX_MCP_TEST_TRIGGER_SOURCE to exercise the bounded trigger/error cleanup path")

    try:
        local_backend.acquire_analog(_analog_request(local_target, trigger_source=local_target.trigger_source))
    except Exception as exc:
        # A simulated device normally times out because no physical edge arrives. Preserve the real
        # DAQmx exception, then prove that cleanup released the device for a fresh transaction.
        assert getattr(exc, "error_code", None) is not None

    retry = local_backend.acquire_analog(_analog_request(local_target))
    assert retry.sample_count_per_channel == 10


@pytest.mark.hardware
@pytest.mark.anyio
async def test_every_mcp_tool_against_local_simulated_device(tmp_path: Path, local_target: LocalTestTarget) -> None:
    server = create_server(_config(local_target, tmp_path))
    common = {
        "device": local_target.device,
        "channels": [local_target.ai_channel],
        "sample_rate_hz": 1_000,
        "sample_count": 10,
        "minimum_voltage": local_target.minimum_voltage,
        "maximum_voltage": local_target.maximum_voltage,
        "terminal_configuration": "DIFFERENTIAL",
    }
    calls = {
        "get_server_status": {},
        "list_devices": {},
        "get_device_details": {"device": local_target.device},
        "list_physical_channels": {"device": local_target.device},
        "self_test_device": {"device": local_target.device},
        "acquire_analog_voltage": common,
        "read_digital_inputs": {"device": local_target.device, "lines": [local_target.di_line]},
        "record_analog_voltage": {**common, "filename": "capture-csv", "format": "csv"},
        "set_analog_outputs": {
            "device": local_target.device,
            "values": {local_target.ao_channel: 0.5},
            "hold_seconds": 0.01,
            "confirm_output": True,
        },
        "generate_analog_output": {
            "device": local_target.device,
            "waveforms": [
                {
                    "channel": local_target.ao_channel,
                    "shape": "sine",
                    "amplitude_voltage": 1.0,
                    "frequency_hz": 5.0,
                }
            ],
            "sample_rate_hz": 100.0,
            "sample_count": 20,
            "confirm_output": True,
        },
        "set_digital_outputs": {
            "device": local_target.device,
            "states": {local_target.do_line: True},
            "hold_seconds": 0.01,
            "confirm_output": True,
        },
        "explain_daqmx_error": {"code": -200284, "message": "samples have not yet been acquired"},
    }

    results = {}
    for name, arguments in calls.items():
        _, structured = await server.call_tool(name, arguments)
        assert structured["ok"] is True, f"{name}: {structured}"
        results[name] = structured

    status = results["get_server_status"]
    assert status["backend"]["name"] == "local"
    assert status["backend"]["available"] is True
    assert status["backend"]["driver_version"]

    devices = results["list_devices"]["devices"]
    assert [device["name"] for device in devices] == [local_target.device]
    assert results["get_device_details"]["device"]["is_simulated"] is True

    acquisition = results["acquire_analog_voltage"]
    assert acquisition["sample_count_per_channel"] == 10
    assert len(acquisition["statistics"]) == 1
    assert len(acquisition["preview"][local_target.ai_channel]) == 4
    assert acquisition["preview_truncated"] is True

    for output_tool in ("set_analog_outputs", "generate_analog_output", "set_digital_outputs"):
        assert results[output_tool]["safe_state_restored"] is True

    csv_path = Path(results["record_analog_voltage"]["path"])
    assert csv_path.is_file()
    assert csv_path.read_text(encoding="utf-8").startswith("sample_index,time_seconds")

    _, tdms = await server.call_tool("record_analog_voltage", {**common, "filename": "capture-tdms", "format": "tdms"})
    assert tdms["ok"] is True, tdms
    tdms_path = Path(tdms["path"])
    with TdmsFile.open(tdms_path) as recording:
        assert len(recording["AnalogInput"][local_target.ai_channel][:]) == 10

    audit_events = [json.loads(line) for line in (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
    assert audit_events
    assert all("values" not in event and "preview" not in event for event in audit_events)


@pytest.mark.hardware
@pytest.mark.anyio
async def test_local_mcp_rejects_unsafe_requests_before_driver_calls(
    tmp_path: Path, local_target: LocalTestTarget
) -> None:
    server = create_server(_config(local_target, tmp_path))
    unsafe_calls = [
        (
            "set_analog_outputs",
            {
                "device": local_target.device,
                "values": {local_target.ao_channel: 0.5},
                "hold_seconds": 0.01,
                "confirm_output": False,
            },
            "OUTPUT_CONFIRMATION_REQUIRED",
        ),
        (
            "set_analog_outputs",
            {
                "device": local_target.device,
                "values": {local_target.ao_channel: 5.1},
                "hold_seconds": 0.01,
                "confirm_output": True,
            },
            "OUTPUT_VOLTAGE_LIMIT",
        ),
        (
            "generate_analog_output",
            {
                "device": local_target.device,
                "waveforms": [
                    {
                        "channel": local_target.ao_channel,
                        "shape": "sine",
                        "amplitude_voltage": 1.0,
                        "frequency_hz": 20.0,
                    }
                ],
                "sample_rate_hz": 100.0,
                "sample_count": 20,
                "confirm_output": True,
            },
            "WAVEFORM_RESOLUTION_LIMIT",
        ),
        (
            "acquire_analog_voltage",
            {
                "device": local_target.device,
                "channels": [local_target.ai_channel],
                "sample_rate_hz": 10_001,
                "sample_count": 10,
                "minimum_voltage": local_target.minimum_voltage,
                "maximum_voltage": local_target.maximum_voltage,
            },
            "SAMPLE_RATE_LIMIT",
        ),
        (
            "acquire_analog_voltage",
            {
                "device": local_target.device,
                "channels": [f"{local_target.device}/ai999"],
                "sample_rate_hz": 1_000,
                "sample_count": 10,
                "minimum_voltage": local_target.minimum_voltage,
                "maximum_voltage": local_target.maximum_voltage,
            },
            "CHANNEL_NOT_ALLOWED",
        ),
        (
            "record_analog_voltage",
            {
                "device": local_target.device,
                "channels": [local_target.ai_channel],
                "sample_rate_hz": 1_000,
                "sample_count": 10,
                "minimum_voltage": local_target.minimum_voltage,
                "maximum_voltage": local_target.maximum_voltage,
                "filename": "../escape",
                "format": "csv",
            },
            "INVALID_RECORDING_PATH",
        ),
        (
            "acquire_analog_voltage",
            {
                "device": local_target.device,
                "channels": [local_target.ai_channel],
                "sample_rate_hz": 1_000,
                "sample_count": 10,
                "minimum_voltage": -3,
                "maximum_voltage": 3,
            },
            "VOLTAGE_RANGE_UNSUPPORTED",
        ),
        (
            "acquire_analog_voltage",
            {
                "device": local_target.device,
                "channels": [local_target.ai_channel],
                "sample_rate_hz": 1_000,
                "sample_count": 10,
                "minimum_voltage": local_target.minimum_voltage,
                "maximum_voltage": local_target.maximum_voltage,
                "terminal_configuration": "PSEUDODIFFERENTIAL",
            },
            "TERMINAL_CONFIGURATION_UNSUPPORTED",
        ),
        (
            "acquire_analog_voltage",
            {
                "device": local_target.device,
                "channels": [local_target.ai_channel],
                "sample_rate_hz": 1_000,
                "sample_count": 10,
                "minimum_voltage": local_target.minimum_voltage,
                "maximum_voltage": local_target.maximum_voltage,
                "trigger_source": f"/{local_target.device}/PFI99",
            },
            "TRIGGER_UNAVAILABLE",
        ),
    ]

    for name, arguments, expected_code in unsafe_calls:
        _, structured = await server.call_tool(name, arguments)
        assert structured["ok"] is False
        assert structured["error"]["code"] == expected_code
