from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import StrictBool, StrictFloat, StrictInt

from daqmx_mcp.models.domain import *  # noqa: F403
from daqmx_mcp.service import DaqmxService


def register_tools(mcp: FastMCP, service: DaqmxService) -> None:
    read_only = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
    records_file = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
    drives_output = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=False)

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
        """List separately allowed analog/digital input and output physical channels for one device."""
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

    @mcp.tool(annotations=drives_output)
    def set_analog_outputs(
        device: str,
        values: dict[str, StrictFloat],
        hold_seconds: StrictFloat,
        confirm_output: StrictBool = False,
    ) -> OutputResult:
        """Drive explicit analog-output voltages for a bounded hold, then restore the configured safe voltage."""
        return service.analog_static_output(
            AnalogStaticOutputRequest(
                device=device, values=values, hold_seconds=hold_seconds, confirm_output=confirm_output
            )
        )

    @mcp.tool(annotations=drives_output)
    def generate_analog_output(
        device: str,
        waveforms: list[AnalogWaveformChannel],
        sample_rate_hz: StrictFloat,
        sample_count: StrictInt | None = None,
        duration_seconds: StrictFloat | None = None,
        confirm_output: StrictBool = False,
    ) -> OutputResult:
        """Generate finite sine, square, or triangle voltages, disable regeneration, then restore safe voltage."""
        return service.analog_waveform_output(
            AnalogWaveformOutputRequest(
                device=device,
                waveforms=waveforms,
                sample_rate_hz=sample_rate_hz,
                sample_count=sample_count,
                duration_seconds=duration_seconds,
                confirm_output=confirm_output,
            )
        )

    @mcp.tool(annotations=drives_output)
    def set_digital_outputs(
        device: str,
        states: dict[str, StrictBool],
        hold_seconds: StrictFloat,
        confirm_output: StrictBool = False,
    ) -> OutputResult:
        """Drive explicit digital lines for a bounded hold, then restore the configured safe state."""
        return service.digital_output(
            DigitalOutputRequest(device=device, states=states, hold_seconds=hold_seconds, confirm_output=confirm_output)
        )

    @mcp.tool(annotations=read_only)
    def explain_daqmx_error(message: str, code: int | None = None) -> ErrorExplanation:
        """Explain a DAQmx error while preserving the supplied numeric code and original message."""
        return service.explain_error(code, message)
