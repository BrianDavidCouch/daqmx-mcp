import pytest
from mcp.server.fastmcp.exceptions import ToolError

from daqmx_mcp.config import ServerConfig
from daqmx_mcp.server import INSTRUCTIONS, create_server


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_server_registers_expected_bounded_tools():
    server = create_server()
    initialization = server._mcp_server.create_initialization_options()
    assert initialization.server_name == "daqmx-mcp"
    assert initialization.server_version == "0.2.0"
    tools = await server.list_tools()
    by_name = {tool.name: tool for tool in tools}
    assert set(by_name) == {
        "get_server_status",
        "list_devices",
        "get_device_details",
        "list_physical_channels",
        "self_test_device",
        "acquire_analog_voltage",
        "read_digital_inputs",
        "record_analog_voltage",
        "set_analog_outputs",
        "generate_analog_output",
        "set_digital_outputs",
        "explain_daqmx_error",
    }
    assert "stop_acquisition" not in by_name
    assert by_name["record_analog_voltage"].annotations.readOnlyHint is False
    output_tools = {"set_analog_outputs", "generate_analog_output", "set_digital_outputs"}
    assert all(by_name[name].annotations.destructiveHint is True for name in output_tools)
    assert all(by_name[name].annotations.readOnlyHint is False for name in output_tools)
    assert all(tool.annotations.destructiveHint is False for name, tool in by_name.items() if name not in output_tools)
    assert "not proof" in INSTRUCTIONS


@pytest.mark.anyio
async def test_every_mcp_tool_executes_against_mock(tmp_path):
    server = create_server(
        ServerConfig(
            recording_directory=tmp_path / "records",
            audit_log_location=tmp_path / "audit.jsonl",
            output_enabled=True,
            allowed_output_channels=["MockDev1/ao0", "MockDev1/port1/line0"],
        )
    )
    calls = {
        "get_server_status": {},
        "list_devices": {},
        "get_device_details": {"device": "MockDev1"},
        "list_physical_channels": {"device": "MockDev1"},
        "self_test_device": {"device": "MockDev1"},
        "acquire_analog_voltage": {
            "device": "MockDev1",
            "channels": ["MockDev1/ai0"],
            "sample_rate_hz": 100,
            "sample_count": 10,
        },
        "read_digital_inputs": {"device": "MockDev1", "lines": ["MockDev1/port0/line0"]},
        "record_analog_voltage": {
            "device": "MockDev1",
            "channels": ["MockDev1/ai0"],
            "sample_rate_hz": 100,
            "sample_count": 10,
            "filename": "mcp-capture",
            "format": "csv",
        },
        "set_analog_outputs": {
            "device": "MockDev1",
            "values": {"MockDev1/ao0": 1.0},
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
        _, structured = await server.call_tool(name, arguments)
        assert structured["ok"] is True, name


@pytest.mark.anyio
async def test_mcp_output_tools_reject_coerced_string_types(tmp_path):
    server = create_server(
        ServerConfig(
            output_enabled=True,
            allowed_output_channels=["MockDev1/ao0", "MockDev1/port1/line0"],
            recording_directory=tmp_path / "records",
            audit_log_location=tmp_path / "audit.jsonl",
        )
    )
    with pytest.raises(ToolError):
        await server.call_tool(
            "set_digital_outputs",
            {
                "device": "MockDev1",
                "states": {"MockDev1/port1/line0": "false"},
                "hold_seconds": 0.1,
                "confirm_output": "true",
            },
        )
