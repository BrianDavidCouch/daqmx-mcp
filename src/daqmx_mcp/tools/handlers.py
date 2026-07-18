from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from daqmx_mcp.models.domain import *  # noqa: F403
from daqmx_mcp.service import DaqmxService


def register_tools(mcp: FastMCP, service: DaqmxService) -> None:
    read_only = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
    records_file = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)

    @mcp.tool(annotations=read_only)
    def get_server_status() -> ServerStatus:
        """Report backend readiness, enforced safety limits, allowlist state, and project warnings."""
        return service.status()

    @mcp.tool(annotations=read_only)
    def list_devices() -> DeviceListResult:
        """List only devices visible through the configured device allowlist."""
        return service.list_devices()

    @mcp.tool(annotations=read_only)
    def get_device_details(device: str) -> DeviceDetailsResult:
        """Get read-only capabilities for one explicit allowed device."""
        return service.get_device_details(device)

    @mcp.tool(annotations=read_only)
    def list_physical_channels(device: str, channel_type: ChannelType | None = None) -> ChannelListResult:
        """List allowed analog-input and/or digital-input physical channels for one device."""
        return service.list_channels(device, channel_type)

    @mcp.tool(annotations=read_only)
    def self_test_device(device: str) -> SelfTestResult:
        """Run NI-DAQmx's brief device self-test; it does not establish electrical safety."""
        return service.self_test(device)

    @mcp.tool(annotations=read_only)
    def acquire_analog_voltage(
        device: str,
        channels: list[str],
        sample_rate_hz: float,
        sample_count: int | None = None,
        duration_seconds: float | None = None,
        terminal_configuration: TerminalConfiguration = TerminalConfiguration.DEFAULT,
        minimum_voltage: float = -10.0,
        maximum_voltage: float = 10.0,
        trigger_source: str | None = None,
        trigger_edge: TriggerEdge = TriggerEdge.RISING,
    ) -> AcquisitionResult:
        """Perform one finite, bounded analog-voltage input transaction and return statistics plus a small preview."""
        request = AnalogAcquisitionRequest(
            device=device,
            channels=channels,
            sample_rate_hz=sample_rate_hz,
            sample_count=sample_count,
            duration_seconds=duration_seconds,
            terminal_configuration=terminal_configuration,
            minimum_voltage=minimum_voltage,
            maximum_voltage=maximum_voltage,
            trigger_source=trigger_source,
            trigger_edge=trigger_edge,
        )
        return service.acquire(request)

    @mcp.tool(annotations=read_only)
    def read_digital_inputs(device: str, lines: list[str]) -> DigitalReadResult:
        """Read one software-timed sample from explicit digital-input lines."""
        return service.digital(DigitalReadRequest(device=device, lines=lines))

    @mcp.tool(annotations=records_file)
    def record_analog_voltage(
        device: str,
        channels: list[str],
        sample_rate_hz: float,
        filename: str,
        format: RecordingFormat = RecordingFormat.TDMS,
        sample_count: int | None = None,
        duration_seconds: float | None = None,
        terminal_configuration: TerminalConfiguration = TerminalConfiguration.DEFAULT,
        minimum_voltage: float = -10.0,
        maximum_voltage: float = 10.0,
        trigger_source: str | None = None,
        trigger_edge: TriggerEdge = TriggerEdge.RISING,
    ) -> RecordingResult:
        """Perform one finite analog input and create a new TDMS or CSV file inside the approved directory."""
        request = AnalogAcquisitionRequest(
            device=device,
            channels=channels,
            sample_rate_hz=sample_rate_hz,
            sample_count=sample_count,
            duration_seconds=duration_seconds,
            terminal_configuration=terminal_configuration,
            minimum_voltage=minimum_voltage,
            maximum_voltage=maximum_voltage,
            trigger_source=trigger_source,
            trigger_edge=trigger_edge,
        )
        return service.record(request, filename, format)

    @mcp.tool(annotations=read_only)
    def explain_daqmx_error(message: str, code: int | None = None) -> ErrorExplanation:
        """Explain a DAQmx error while preserving the supplied numeric code and original message."""
        return service.explain_error(code, message)
