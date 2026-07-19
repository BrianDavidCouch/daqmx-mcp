from __future__ import annotations

import json
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters, stdio_client

from daqmx_mcp.config import ServerConfig


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_real_stdio_session_exercises_every_tool_with_mock_backend(tmp_path: Path) -> None:
    config = ServerConfig(
        allowed_devices=["MockDev1"],
        allowed_channels=["MockDev1/ai0", "MockDev1/port0/line0"],
        output_enabled=True,
        allowed_output_channels=["MockDev1/ao0", "MockDev1/port1/line0"],
        maximum_mcp_response_samples=4,
        recording_directory=tmp_path / "records",
        audit_log_location=tmp_path / "audit.jsonl",
    )
    config_path = tmp_path / "stdio-config.json"
    config_path.write_text(json.dumps(config.model_dump(mode="json")), encoding="utf-8")

    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "daqmx_mcp", "--config", str(config_path)],
    )
    async with (
        stdio_client(parameters) as streams,
        ClientSession(*streams, read_timeout_seconds=timedelta(seconds=10)) as session,
    ):
        initialization = await session.initialize()
        assert initialization.protocolVersion == "2025-11-25"
        assert initialization.serverInfo.name == "daqmx-mcp"
        assert initialization.serverInfo.version == "0.2.0"

        tools = await session.list_tools()
        by_name = {tool.name: tool for tool in tools.tools}
        assert len(by_name) == 12
        for name in ("set_analog_outputs", "generate_analog_output", "set_digital_outputs"):
            assert by_name[name].annotations is not None
            assert by_name[name].annotations.destructiveHint is True

        common = {
            "device": "MockDev1",
            "channels": ["MockDev1/ai0"],
            "sample_rate_hz": 100.0,
            "sample_count": 20,
        }
        calls: dict[str, dict[str, object]] = {
            "get_server_status": {},
            "list_devices": {},
            "get_device_details": {"device": "MockDev1"},
            "list_physical_channels": {"device": "MockDev1"},
            "self_test_device": {"device": "MockDev1"},
            "acquire_analog_voltage": common,
            "read_digital_inputs": {"device": "MockDev1", "lines": ["MockDev1/port0/line0"]},
            "record_analog_voltage": {**common, "filename": "stdio-capture", "format": "csv"},
            "set_analog_outputs": {
                "device": "MockDev1",
                "values": {"MockDev1/ao0": 0.5},
                "hold_seconds": 0.01,
                "confirm_output": True,
            },
            "generate_analog_output": {
                "device": "MockDev1",
                "waveforms": [
                    {
                        "channel": "MockDev1/ao0",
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
                "device": "MockDev1",
                "states": {"MockDev1/port1/line0": True},
                "hold_seconds": 0.01,
                "confirm_output": True,
            },
            "explain_daqmx_error": {"code": -200284, "message": "samples have not yet been acquired"},
        }
        for name, arguments in calls.items():
            result = await session.call_tool(name, arguments)
            assert result.isError is False, name
            assert result.structuredContent is not None, name
            assert result.structuredContent["ok"] is True, name
            if name in ("set_analog_outputs", "generate_analog_output", "set_digital_outputs"):
                assert result.structuredContent["safe_state_restored"] is True
