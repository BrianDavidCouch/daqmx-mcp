import pytest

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
    assert initialization.server_version == "0.1.0"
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
        "explain_daqmx_error",
    }
    assert "stop_acquisition" not in by_name
    assert by_name["record_analog_voltage"].annotations.readOnlyHint is False
    assert all(tool.annotations.destructiveHint is False for tool in tools)
    assert "not proof" in INSTRUCTIONS


@pytest.mark.anyio
async def test_every_mcp_tool_executes_against_mock(tmp_path):
    server = create_server(
        ServerConfig(recording_directory=tmp_path / "records", audit_log_location=tmp_path / "audit.jsonl")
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
        "explain_daqmx_error": {"code": -200284, "message": "samples have not yet been acquired"},
    }
    for name, arguments in calls.items():
        _, structured = await server.call_tool(name, arguments)
        assert structured["ok"] is True, name
