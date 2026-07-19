from __future__ import annotations

import math
from datetime import datetime, timezone

from daqmx_mcp import __version__
from daqmx_mcp.audit import AuditLogger
from daqmx_mcp.backends import DaqBackend
from daqmx_mcp.config import ServerConfig
from daqmx_mcp.errors import translate_exception
from daqmx_mcp.models.domain import *  # noqa: F403
from daqmx_mcp.recording import write_recording
from daqmx_mcp.safety import SafetyPolicy
from daqmx_mcp.statistics import summarize

_SAFETY_WARNING = "AI-generated hardware configurations require review by a qualified person before use."
_OUTPUT_WARNING = (
    "This command drives physical terminals. Software success does not prove the commanded voltage/state reached "
    "the load or that the connected system is safe."
)


class DaqmxService:
    def __init__(self, config: ServerConfig, backend: DaqBackend):
        self.config = config
        self.backend = backend
        self.safety = SafetyPolicy(config)
        self.audit = AuditLogger(config.audit_log_location, config.audit_log_verbosity)

    def status(self) -> ServerStatus:
        return ServerStatus(
            version=__version__,
            backend=self.backend.status(),
            limits={
                "maximum_sample_rate_hz": self.config.maximum_sample_rate_hz,
                "maximum_finite_samples": self.config.maximum_finite_samples,
                "maximum_acquisition_duration_seconds": self.config.maximum_acquisition_duration_seconds,
                "maximum_channels_per_request": self.config.maximum_channels_per_request,
                "maximum_mcp_response_samples": self.config.maximum_mcp_response_samples,
                "maximum_output_sample_rate_hz": self.config.maximum_output_sample_rate_hz,
                "maximum_output_finite_samples": self.config.maximum_output_finite_samples,
                "maximum_output_duration_seconds": self.config.maximum_output_duration_seconds,
                "maximum_output_hold_seconds": self.config.maximum_output_hold_seconds,
                "maximum_output_channels_per_request": self.config.maximum_output_channels_per_request,
                "minimum_analog_output_voltage": self.config.minimum_analog_output_voltage,
                "maximum_analog_output_voltage": self.config.maximum_analog_output_voltage,
            },
            allowlist={
                "devices": len(self.config.allowed_devices),
                "channels": len(self.config.allowed_channels),
                "output_channels": len(self.config.allowed_output_channels),
                "output_enabled": self.config.output_enabled,
                "fail_closed": True,
            },
            warnings=[_SAFETY_WARNING, "Tool results are not proof that a connected system is electrically safe."],
        )

    def list_devices(self) -> DeviceListResult:
        try:
            devices = [d for d in self.backend.list_devices() if d.name in self.config.allowed_devices]
            self.audit.write("list_devices", "success", returned=len(devices))
            return DeviceListResult(ok=True, devices=devices)
        except Exception as exc:
            return DeviceListResult(ok=False, error=translate_exception(exc, "list_devices"))

    def get_device_details(self, device: str) -> DeviceDetailsResult:
        try:
            self.safety.device(device)
            return DeviceDetailsResult(ok=True, device=self.backend.get_device_details(device))
        except Exception as exc:
            return DeviceDetailsResult(ok=False, error=translate_exception(exc, "get_device_details"))

    def list_channels(self, device: str, channel_type: ChannelType | None) -> ChannelListResult:
        try:
            self.safety.device(device)
            allowed = set(self.config.allowed_channels) | set(self.config.allowed_output_channels)
            channels = [
                c
                for c in self.backend.list_physical_channels(device)
                if c.name in allowed and (channel_type is None or c.channel_type is channel_type)
            ]
            return ChannelListResult(ok=True, channels=channels)
        except Exception as exc:
            return ChannelListResult(ok=False, error=translate_exception(exc, "list_physical_channels"))

    def self_test(self, device: str) -> SelfTestResult:
        try:
            self.safety.device(device)
            message = self.backend.self_test_device(device)
            self.audit.write("self_test_device", "success", device=device)
            return SelfTestResult(ok=True, device=device, passed=True, message=message)
        except Exception as exc:
            self.audit.write("self_test_device", "error", device=device)
            return SelfTestResult(
                ok=False, device=device, message="Self-test failed.", error=translate_exception(exc, "self_test_device")
            )

    def _acquire_data(self, request: AnalogAcquisitionRequest) -> tuple[AnalogAcquisitionRequest, AcquisitionData]:
        checked = self.safety.analog(request)
        return checked, self.backend.acquire_analog(checked)

    def _result(self, request: AnalogAcquisitionRequest, data: AcquisitionData) -> AcquisitionResult:
        limit = self.config.maximum_mcp_response_samples
        return AcquisitionResult(
            ok=True,
            device=data.device,
            channels=list(data.values),
            sample_rate_hz=data.sample_rate_hz,
            sample_count_per_channel=data.sample_count_per_channel,
            duration_seconds=data.sample_count_per_channel / data.sample_rate_hz,
            started_at=data.started_at,
            completed_at=data.completed_at,
            statistics=[summarize(channel, values) for channel, values in data.values.items()],
            preview={channel: values[:limit] for channel, values in data.values.items()},
            preview_truncated=data.sample_count_per_channel > limit,
            warnings=[_SAFETY_WARNING, "Timestamps are host timestamps, not guaranteed hardware timestamps."],
        )

    def acquire(self, request: AnalogAcquisitionRequest) -> AcquisitionResult:
        try:
            checked, data = self._acquire_data(request)
            result = self._result(checked, data)
            self.audit.write(
                "acquire_analog_voltage",
                "success",
                device=checked.device,
                channels=checked.channels,
                sample_rate_hz=checked.sample_rate_hz,
                sample_count=checked.sample_count,
            )
            return result
        except Exception as exc:
            self.audit.write("acquire_analog_voltage", "error", device=request.device, channels=request.channels)
            return AcquisitionResult(
                ok=False, error=translate_exception(exc, "acquire_analog_voltage"), warnings=[_SAFETY_WARNING]
            )

    def digital(self, request: DigitalReadRequest) -> DigitalReadResult:
        try:
            self.safety.digital(request)
            values = self.backend.read_digital(request)
            self.audit.write("read_digital_inputs", "success", device=request.device, lines=request.lines)
            return DigitalReadResult(ok=True, device=request.device, values=values, read_at=datetime.now(timezone.utc))
        except Exception as exc:
            return DigitalReadResult(ok=False, error=translate_exception(exc, "read_digital_inputs"))

    def record(self, request: AnalogAcquisitionRequest, filename: str, format: RecordingFormat) -> RecordingResult:
        try:
            path = self.safety.recording_path(filename, format)
            checked, data = self._acquire_data(request)
            size = write_recording(path, format, data)
            acquisition = self._result(checked, data)
            self.audit.write(
                "record_analog_voltage",
                "success",
                device=checked.device,
                channels=checked.channels,
                sample_count=checked.sample_count,
                format=format.value,
                path=str(path),
            )
            return RecordingResult(ok=True, acquisition=acquisition, path=path, format=format, bytes_written=size)
        except Exception as exc:
            self.audit.write(
                "record_analog_voltage", "error", device=request.device, channels=request.channels, format=format.value
            )
            return RecordingResult(ok=False, error=translate_exception(exc, "record_analog_voltage"))

    def analog_static_output(self, request: AnalogStaticOutputRequest) -> OutputResult:
        try:
            self.safety.analog_static_output(request)
            execution = self.backend.write_analog_static(request, self.config.analog_output_safe_state_voltage)
            self.audit.write(
                "set_analog_outputs",
                "success",
                device=request.device,
                channels=list(request.values),
                hold_seconds=request.hold_seconds,
                safe_state_restored=execution.safe_state_restored,
            )
            return OutputResult(
                ok=True,
                operation=execution.operation,
                device=execution.device,
                channels=execution.channels,
                duration_seconds=request.hold_seconds,
                started_at=execution.started_at,
                completed_at=execution.completed_at,
                commanded_values=request.values,
                safe_state_restored=execution.safe_state_restored,
                warnings=[_SAFETY_WARNING, _OUTPUT_WARNING],
            )
        except Exception as exc:
            self.audit.write("set_analog_outputs", "error", device=request.device, channels=list(request.values))
            return OutputResult(
                ok=False,
                error=translate_exception(exc, "set_analog_outputs"),
                warnings=[_SAFETY_WARNING, _OUTPUT_WARNING],
            )

    @staticmethod
    def _waveform_samples(request: AnalogWaveformOutputRequest) -> dict[str, list[float]]:
        count = int(request.sample_count or 0)
        result: dict[str, list[float]] = {}
        for waveform in request.waveforms:
            phase = math.radians(waveform.phase_degrees)
            samples = []
            for index in range(count):
                angle = 2 * math.pi * waveform.frequency_hz * index / request.sample_rate_hz + phase
                if waveform.shape is WaveformShape.SINE:
                    normalized = math.sin(angle)
                elif waveform.shape is WaveformShape.SQUARE:
                    normalized = 1.0 if math.sin(angle) >= 0 else -1.0
                else:
                    normalized = 2.0 / math.pi * math.asin(math.sin(angle))
                samples.append(waveform.offset_voltage + waveform.amplitude_voltage * normalized)
            result[waveform.channel] = samples
        return result

    def analog_waveform_output(self, request: AnalogWaveformOutputRequest) -> OutputResult:
        try:
            checked = self.safety.analog_waveform_output(request)
            values = self._waveform_samples(checked)
            execution = self.backend.generate_analog(checked, values, self.config.analog_output_safe_state_voltage)
            limit = self.config.maximum_mcp_response_samples
            self.audit.write(
                "generate_analog_output",
                "success",
                device=checked.device,
                channels=list(values),
                sample_rate_hz=checked.sample_rate_hz,
                sample_count=checked.sample_count,
                safe_state_restored=execution.safe_state_restored,
            )
            return OutputResult(
                ok=True,
                operation=execution.operation,
                device=execution.device,
                channels=execution.channels,
                sample_rate_hz=checked.sample_rate_hz,
                sample_count_per_channel=checked.sample_count,
                duration_seconds=checked.duration_seconds,
                started_at=execution.started_at,
                completed_at=execution.completed_at,
                statistics=[summarize(channel, samples) for channel, samples in values.items()],
                preview={channel: samples[:limit] for channel, samples in values.items()},
                preview_truncated=int(checked.sample_count or 0) > limit,
                safe_state_restored=execution.safe_state_restored,
                warnings=[_SAFETY_WARNING, _OUTPUT_WARNING],
            )
        except Exception as exc:
            self.audit.write(
                "generate_analog_output",
                "error",
                device=request.device,
                channels=[waveform.channel for waveform in request.waveforms],
            )
            return OutputResult(
                ok=False,
                error=translate_exception(exc, "generate_analog_output"),
                warnings=[_SAFETY_WARNING, _OUTPUT_WARNING],
            )

    def digital_output(self, request: DigitalOutputRequest) -> OutputResult:
        try:
            self.safety.digital_output(request)
            execution = self.backend.write_digital(request, self.config.digital_output_safe_state)
            self.audit.write(
                "set_digital_outputs",
                "success",
                device=request.device,
                channels=list(request.states),
                hold_seconds=request.hold_seconds,
                safe_state_restored=execution.safe_state_restored,
            )
            return OutputResult(
                ok=True,
                operation=execution.operation,
                device=execution.device,
                channels=execution.channels,
                duration_seconds=request.hold_seconds,
                started_at=execution.started_at,
                completed_at=execution.completed_at,
                commanded_values=request.states,
                safe_state_restored=execution.safe_state_restored,
                warnings=[_SAFETY_WARNING, _OUTPUT_WARNING],
            )
        except Exception as exc:
            self.audit.write("set_digital_outputs", "error", device=request.device, channels=list(request.states))
            return OutputResult(
                ok=False,
                error=translate_exception(exc, "set_digital_outputs"),
                warnings=[_SAFETY_WARNING, _OUTPUT_WARNING],
            )

    def explain_error(self, code: int | None, message: str) -> ErrorExplanation:
        text = message.lower()
        if code == -200220 or "device identifier is invalid" in text:
            category, explanation, actions = (
                "device",
                "The named device was not found by NI-DAQmx.",
                ["Confirm the device name in NI MAX.", "Call list_devices and use an explicitly allowed name."],
            )
        elif code == -200088 or "task specified is invalid" in text:
            category, explanation, actions = (
                "task",
                "The DAQmx task handle is invalid or was already cleared.",
                ["Do not reuse a completed transaction.", "Retry with a new bounded acquisition."],
            )
        elif code == -200284 or "samples have not yet been acquired" in text or "timeout" in text:
            category, explanation, actions = (
                "timeout",
                "The finite read did not complete before its timeout, often because a trigger or clock did not arrive.",
                ["Verify the trigger source and wiring.", "Check the sample clock and finite duration."],
            )
        elif code == -50103 or "resource is reserved" in text:
            category, explanation, actions = (
                "resource",
                "A requested hardware resource is reserved by another task or process.",
                [
                    "Close NI MAX test panels and other acquisition programs.",
                    "Wait for the existing task to clear, then retry.",
                ],
            )
        else:
            category, explanation, actions = (
                "unknown",
                "No curated explanation matches this error. Preserve the code and full message "
                "when consulting NI documentation.",
                [
                    "Check NI's error-code documentation.",
                    "Verify driver version, device support, configuration, and wiring.",
                ],
            )
        return ErrorExplanation(
            supplied_code=code,
            supplied_message=message,
            category=category,
            explanation=explanation,
            suggested_actions=actions,
            warning=(
                "This explanation is diagnostic guidance, not proof of electrical safety or hardware compatibility."
            ),
        )
