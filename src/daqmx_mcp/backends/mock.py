from __future__ import annotations

import math
from datetime import datetime, timezone

from daqmx_mcp.models.domain import *  # noqa: F403


class MockDaqBackend:
    name = "mock"

    def __init__(self) -> None:
        self.output_history: list[dict[str, object]] = []

    def status(self) -> BackendStatus:
        return BackendStatus(
            name=self.name,
            available=True,
            dependency_version=None,
            detail="Deterministic software backend; no NI driver or hardware is used.",
        )

    def _check(self, device: str) -> None:
        if device != "MockDev1":
            raise ValueError(f"mock device {device!r} does not exist")

    def list_devices(self) -> list[DeviceSummary]:
        return [
            DeviceSummary(
                name="MockDev1",
                product_type="Deterministic mock multifunction DAQ",
                serial_number="MOCK-0001",
                is_simulated=True,
            )
        ]

    def get_device_details(self, device: str) -> DeviceDetails:
        self._check(device)
        return DeviceDetails(
            name=device,
            product_type="Deterministic mock multifunction DAQ",
            product_category="Mock",
            serial_number="MOCK-0001",
            is_simulated=True,
            analog_input_channels=2,
            digital_input_lines=2,
            analog_output_channels=2,
            digital_output_lines=2,
            max_single_channel_rate_hz=100_000.0,
            max_multi_channel_rate_hz=50_000.0,
            max_analog_output_rate_hz=50_000.0,
            supported_analog_voltage_ranges=[
                AnalogVoltageRange(minimum_voltage=-10.0, maximum_voltage=10.0),
                AnalogVoltageRange(minimum_voltage=-5.0, maximum_voltage=5.0),
                AnalogVoltageRange(minimum_voltage=-1.0, maximum_voltage=1.0),
            ],
            supported_analog_output_voltage_ranges=[
                AnalogVoltageRange(minimum_voltage=-10.0, maximum_voltage=10.0),
                AnalogVoltageRange(minimum_voltage=-5.0, maximum_voltage=5.0),
            ],
            terminals=[f"/{device}/PFI0", f"/{device}/PFI1"],
        )

    def list_physical_channels(self, device: str) -> list[PhysicalChannel]:
        self._check(device)
        terms = list(TerminalConfiguration)
        return [
            PhysicalChannel(
                name=f"{device}/ai0", channel_type=ChannelType.ANALOG_INPUT, supported_terminal_configurations=terms
            ),
            PhysicalChannel(
                name=f"{device}/ai1", channel_type=ChannelType.ANALOG_INPUT, supported_terminal_configurations=terms
            ),
            PhysicalChannel(name=f"{device}/port0/line0", channel_type=ChannelType.DIGITAL_INPUT),
            PhysicalChannel(name=f"{device}/port0/line1", channel_type=ChannelType.DIGITAL_INPUT),
            PhysicalChannel(name=f"{device}/ao0", channel_type=ChannelType.ANALOG_OUTPUT),
            PhysicalChannel(name=f"{device}/ao1", channel_type=ChannelType.ANALOG_OUTPUT),
            PhysicalChannel(name=f"{device}/port1/line0", channel_type=ChannelType.DIGITAL_OUTPUT),
            PhysicalChannel(name=f"{device}/port1/line1", channel_type=ChannelType.DIGITAL_OUTPUT),
        ]

    def self_test_device(self, device: str) -> str:
        self._check(device)
        return "Mock self-test passed; this does not test physical hardware."

    def acquire_analog(self, request: AnalogAcquisitionRequest) -> AcquisitionData:
        self._check(request.device)
        started = datetime.now(timezone.utc)
        count = int(request.sample_count or 0)
        values: dict[str, list[float]] = {}
        for index, channel in enumerate(request.channels):
            phase = index * math.pi / 4
            offset = index * 0.25
            values[channel] = [
                round(offset + math.sin(2 * math.pi * 5 * (i / request.sample_rate_hz) + phase), 9)
                for i in range(count)
            ]
        return AcquisitionData(
            device=request.device,
            sample_rate_hz=request.sample_rate_hz,
            sample_count_per_channel=count,
            started_at=started,
            completed_at=datetime.now(timezone.utc),
            values=values,
        )

    def read_digital(self, request: DigitalReadRequest) -> dict[str, bool]:
        self._check(request.device)
        return {line: index % 2 == 0 for index, line in enumerate(request.lines)}

    def _output_execution(self, device: str, operation: OutputOperation, channels: list[str]) -> OutputExecutionData:
        started = datetime.now(timezone.utc)
        self.output_history.append(
            {"device": device, "operation": operation.value, "channels": channels, "safe_state_restored": True}
        )
        return OutputExecutionData(
            device=device,
            operation=operation,
            channels=channels,
            started_at=started,
            completed_at=datetime.now(timezone.utc),
            safe_state_restored=True,
        )

    def write_analog_static(self, request: AnalogStaticOutputRequest, safe_state_voltage: float) -> OutputExecutionData:
        self._check(request.device)
        _ = safe_state_voltage
        return self._output_execution(request.device, OutputOperation.ANALOG_STATIC, list(request.values))

    def generate_analog(
        self, request: AnalogWaveformOutputRequest, values: dict[str, list[float]], safe_state_voltage: float
    ) -> OutputExecutionData:
        self._check(request.device)
        _ = safe_state_voltage
        if any(len(samples) != request.sample_count for samples in values.values()):
            raise ValueError("mock output sample count does not match the request")
        return self._output_execution(request.device, OutputOperation.ANALOG_WAVEFORM, list(values))

    def write_digital(self, request: DigitalOutputRequest, safe_state: bool) -> OutputExecutionData:
        self._check(request.device)
        _ = safe_state
        return self._output_execution(request.device, OutputOperation.DIGITAL_STATIC, list(request.states))
