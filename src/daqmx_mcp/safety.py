from __future__ import annotations

import math
import re
from pathlib import Path

from daqmx_mcp.config import ServerConfig
from daqmx_mcp.errors import safety_error
from daqmx_mcp.models.domain import (
    AnalogAcquisitionRequest,
    AnalogStaticOutputRequest,
    AnalogWaveformOutputRequest,
    DigitalOutputRequest,
    DigitalReadRequest,
    RecordingFormat,
)

_DEVICE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
_AI = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}/ai[0-9]+$")
_DI = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}/port[0-9]+/line[0-9]+$")
_AO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}/ao[0-9]+$")
_DO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}/port[0-9]+/line[0-9]+$")


class SafetyPolicy:
    def __init__(self, config: ServerConfig):
        self.config = config

    def device(self, name: str) -> None:
        if not _DEVICE.fullmatch(name):
            raise safety_error("INVALID_DEVICE_NAME", "device name has an invalid form", device=name)
        if name not in self.config.allowed_devices:
            raise safety_error("DEVICE_NOT_ALLOWED", "device is not in allowed_devices", device=name)

    def channels(self, device: str, names: list[str], kind: str) -> None:
        self.device(device)
        if not names or len(names) > self.config.maximum_channels_per_request:
            raise safety_error("CHANNEL_COUNT_LIMIT", "channel count is outside the configured bound", count=len(names))
        if len(set(names)) != len(names):
            raise safety_error("DUPLICATE_CHANNEL", "duplicate channels are not permitted")
        pattern = _AI if kind == "analog" else _DI
        for name in names:
            if not pattern.fullmatch(name) or not name.startswith(f"{device}/"):
                raise safety_error("INVALID_CHANNEL", f"invalid {kind} input channel", channel=name)
            if name not in self.config.allowed_channels:
                raise safety_error("CHANNEL_NOT_ALLOWED", "channel is not in allowed_channels", channel=name)

    def output_channels(self, device: str, names: list[str], kind: str) -> None:
        self.device(device)
        if not names or len(names) > self.config.maximum_output_channels_per_request:
            raise safety_error(
                "OUTPUT_CHANNEL_COUNT_LIMIT", "output channel count is outside the configured bound", count=len(names)
            )
        if len(set(names)) != len(names):
            raise safety_error("DUPLICATE_OUTPUT_CHANNEL", "duplicate output channels are not permitted")
        pattern = _AO if kind == "analog" else _DO
        for name in names:
            if not pattern.fullmatch(name) or not name.startswith(f"{device}/"):
                raise safety_error("INVALID_OUTPUT_CHANNEL", f"invalid {kind} output channel", channel=name)
            if name not in self.config.allowed_output_channels:
                raise safety_error(
                    "OUTPUT_CHANNEL_NOT_ALLOWED", "channel is not in allowed_output_channels", channel=name
                )

    def _output_authorized(self, confirm_output: bool) -> None:
        if not self.config.output_enabled:
            raise safety_error("OUTPUT_DISABLED", "output operations are disabled by server configuration")
        if confirm_output is not True:
            raise safety_error(
                "OUTPUT_CONFIRMATION_REQUIRED",
                "confirm_output must be true after a qualified person reviews the output configuration and wiring",
            )

    def analog(self, request: AnalogAcquisitionRequest) -> AnalogAcquisitionRequest:
        self.channels(request.device, request.channels, "analog")
        if (request.sample_count is None) == (request.duration_seconds is None):
            raise safety_error("FINITE_BOUND_REQUIRED", "specify exactly one of sample_count or duration_seconds")
        if not all(
            math.isfinite(x) for x in (request.sample_rate_hz, request.minimum_voltage, request.maximum_voltage)
        ):
            raise safety_error("NONFINITE_VALUE", "sample rate and voltage range must be finite")
        if request.minimum_voltage >= request.maximum_voltage:
            raise safety_error("INVALID_VOLTAGE_RANGE", "minimum_voltage must be less than maximum_voltage")
        if request.sample_rate_hz > self.config.maximum_sample_rate_hz:
            raise safety_error(
                "SAMPLE_RATE_LIMIT", "sample rate exceeds configured maximum", requested=request.sample_rate_hz
            )
        count = request.sample_count
        if count is None:
            assert request.duration_seconds is not None
            count = math.ceil(request.sample_rate_hz * request.duration_seconds)
        duration = count / request.sample_rate_hz
        if count > self.config.maximum_finite_samples:
            raise safety_error("SAMPLE_COUNT_LIMIT", "sample count exceeds configured maximum", requested=count)
        if duration > self.config.maximum_acquisition_duration_seconds:
            raise safety_error("DURATION_LIMIT", "acquisition duration exceeds configured maximum", requested=duration)
        if request.trigger_source is not None:
            expected = re.compile(rf"^/{re.escape(request.device)}/PFI[0-9]+$")
            if not expected.fullmatch(request.trigger_source):
                raise safety_error(
                    "INVALID_TRIGGER", "trigger_source must be an explicit PFI terminal on the selected device"
                )
        return request.model_copy(update={"sample_count": count, "duration_seconds": duration})

    def digital(self, request: DigitalReadRequest) -> None:
        self.channels(request.device, request.lines, "digital")

    def analog_static_output(self, request: AnalogStaticOutputRequest) -> None:
        self._output_authorized(request.confirm_output)
        self.output_channels(request.device, list(request.values), "analog")
        if request.hold_seconds > self.config.maximum_output_hold_seconds:
            raise safety_error(
                "OUTPUT_HOLD_LIMIT",
                "output hold time exceeds configured maximum",
                requested=request.hold_seconds,
                maximum=self.config.maximum_output_hold_seconds,
            )
        for channel, value in request.values.items():
            if not math.isfinite(value):
                raise safety_error("NONFINITE_OUTPUT_VALUE", "analog output values must be finite", channel=channel)
            if not self.config.minimum_analog_output_voltage <= value <= self.config.maximum_analog_output_voltage:
                raise safety_error(
                    "OUTPUT_VOLTAGE_LIMIT",
                    "analog output value is outside configured voltage bounds",
                    channel=channel,
                    requested=value,
                    minimum=self.config.minimum_analog_output_voltage,
                    maximum=self.config.maximum_analog_output_voltage,
                )

    def analog_waveform_output(self, request: AnalogWaveformOutputRequest) -> AnalogWaveformOutputRequest:
        self._output_authorized(request.confirm_output)
        channels = [waveform.channel for waveform in request.waveforms]
        self.output_channels(request.device, channels, "analog")
        if (request.sample_count is None) == (request.duration_seconds is None):
            raise safety_error(
                "FINITE_OUTPUT_BOUND_REQUIRED", "specify exactly one of sample_count or duration_seconds"
            )
        if not math.isfinite(request.sample_rate_hz):
            raise safety_error("NONFINITE_OUTPUT_VALUE", "output sample rate must be finite")
        if request.sample_rate_hz > self.config.maximum_output_sample_rate_hz:
            raise safety_error(
                "OUTPUT_SAMPLE_RATE_LIMIT",
                "output sample rate exceeds configured maximum",
                requested=request.sample_rate_hz,
                maximum=self.config.maximum_output_sample_rate_hz,
            )
        count = request.sample_count
        if count is None:
            assert request.duration_seconds is not None
            count = math.ceil(request.sample_rate_hz * request.duration_seconds)
        duration = count / request.sample_rate_hz
        if count > self.config.maximum_output_finite_samples:
            raise safety_error(
                "OUTPUT_SAMPLE_COUNT_LIMIT",
                "output sample count exceeds configured maximum",
                requested=count,
                maximum=self.config.maximum_output_finite_samples,
            )
        if duration > self.config.maximum_output_duration_seconds:
            raise safety_error(
                "OUTPUT_DURATION_LIMIT",
                "output duration exceeds configured maximum",
                requested=duration,
                maximum=self.config.maximum_output_duration_seconds,
            )
        for waveform in request.waveforms:
            numeric = (
                waveform.amplitude_voltage,
                waveform.offset_voltage,
                waveform.frequency_hz,
                waveform.phase_degrees,
            )
            if not all(math.isfinite(value) for value in numeric):
                raise safety_error(
                    "NONFINITE_OUTPUT_VALUE", "waveform parameters must be finite", channel=waveform.channel
                )
            low = waveform.offset_voltage - waveform.amplitude_voltage
            high = waveform.offset_voltage + waveform.amplitude_voltage
            if low < self.config.minimum_analog_output_voltage or high > self.config.maximum_analog_output_voltage:
                raise safety_error(
                    "OUTPUT_VOLTAGE_LIMIT",
                    "waveform extrema exceed configured voltage bounds",
                    channel=waveform.channel,
                    minimum=low,
                    maximum=high,
                )
            required_rate = waveform.frequency_hz * self.config.minimum_waveform_samples_per_cycle
            if request.sample_rate_hz < required_rate:
                raise safety_error(
                    "WAVEFORM_RESOLUTION_LIMIT",
                    "sample rate is too low for the configured minimum samples per cycle",
                    channel=waveform.channel,
                    requested_rate=request.sample_rate_hz,
                    required_rate=required_rate,
                )
        return request.model_copy(update={"sample_count": count, "duration_seconds": duration})

    def digital_output(self, request: DigitalOutputRequest) -> None:
        self._output_authorized(request.confirm_output)
        self.output_channels(request.device, list(request.states), "digital")
        if request.hold_seconds > self.config.maximum_output_hold_seconds:
            raise safety_error(
                "OUTPUT_HOLD_LIMIT",
                "output hold time exceeds configured maximum",
                requested=request.hold_seconds,
                maximum=self.config.maximum_output_hold_seconds,
            )

    def recording_path(self, filename: str, format: RecordingFormat) -> Path:
        if format.value not in self.config.allowed_recording_formats:
            raise safety_error("FORMAT_NOT_ALLOWED", "recording format is not allowed", format=format.value)
        if not filename or filename != Path(filename).name or filename in {".", ".."} or "\x00" in filename:
            raise safety_error("INVALID_RECORDING_PATH", "filename must be a simple basename without path components")
        suffix = f".{format.value}"
        if Path(filename).suffix and Path(filename).suffix.lower() != suffix:
            raise safety_error("FORMAT_EXTENSION_MISMATCH", "filename extension does not match format")
        final = self.config.recording_directory / (filename if filename.lower().endswith(suffix) else filename + suffix)
        final = final.resolve()
        try:
            final.relative_to(self.config.recording_directory.resolve())
        except ValueError as exc:
            raise safety_error("PATH_TRAVERSAL", "recording path escaped the approved directory") from exc
        if final.exists():
            raise safety_error("RECORDING_EXISTS", "refusing to overwrite an existing recording", path=str(final))
        return final
