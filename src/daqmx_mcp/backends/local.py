from __future__ import annotations

import importlib
import math
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from types import ModuleType
from typing import Any

from daqmx_mcp.errors import output_cleanup_error, safety_error
from daqmx_mcp.models.domain import *  # noqa: F403

_DRIVER_TERMINAL_NAMES = {
    TerminalConfiguration.DEFAULT: "DEFAULT",
    TerminalConfiguration.RSE: "RSE",
    TerminalConfiguration.NRSE: "NRSE",
    TerminalConfiguration.DIFFERENTIAL: "DIFF",
    TerminalConfiguration.PSEUDODIFFERENTIAL: "PSEUDO_DIFF",
}
_TERMINAL_CONFIGURATION_BY_DRIVER_NAME = {name: model for model, name in _DRIVER_TERMINAL_NAMES.items()}


class LocalDaqmxBackend:
    name = "local"

    def __init__(self, module: ModuleType | Any | None = None):
        self._module = module
        self._load_error: Exception | None = None
        if self._module is None:
            try:
                self._module = importlib.import_module("nidaqmx")
                importlib.import_module("nidaqmx.constants")
            except Exception as exc:  # driver absence and unsupported OS are diagnostics
                self._load_error = exc

    def _require(self) -> Any:
        if self._module is None:
            raise RuntimeError(f"nidaqmx local backend unavailable: {self._load_error}")
        return self._module

    def _system(self) -> Any:
        return self._require().system.System.local()

    def status(self) -> BackendStatus:
        if self._module is None:
            return BackendStatus(
                name=self.name, available=False, detail=f"nidaqmx import/driver failed: {self._load_error}"
            )
        try:
            driver = self._system().driver_version
            driver_text = f"{driver.major_version}.{driver.minor_version}.{driver.update_version}"
            try:
                dependency = version("nidaqmx")
            except PackageNotFoundError:
                dependency = "injected/test module"
            return BackendStatus(
                name=self.name,
                available=True,
                driver_version=driver_text,
                dependency_version=dependency,
                detail="Local NI-DAQmx backend is available.",
            )
        except Exception as exc:
            return BackendStatus(name=self.name, available=False, detail=f"NI-DAQmx driver unavailable: {exc}")

    def list_devices(self) -> list[DeviceSummary]:
        return [
            DeviceSummary(
                name=d.name,
                product_type=d.product_type,
                serial_number=str(d.serial_num) if d.serial_num else None,
                is_simulated=bool(d.is_simulated),
            )
            for d in self._system().devices
        ]

    def _device(self, name: str) -> Any:
        return self._system().devices[name]

    @staticmethod
    def _paired_voltage_ranges(raw_values: Any) -> list[AnalogVoltageRange]:
        raw = [float(value) for value in raw_values]
        return [
            AnalogVoltageRange(minimum_voltage=raw[index], maximum_voltage=raw[index + 1])
            for index in range(0, len(raw) - 1, 2)
        ]

    @classmethod
    def _voltage_ranges(cls, device: Any) -> list[AnalogVoltageRange]:
        return cls._paired_voltage_ranges(device.ai_voltage_rngs)

    @classmethod
    def _output_voltage_ranges(cls, device: Any) -> list[AnalogVoltageRange]:
        return cls._paired_voltage_ranges(device.ao_voltage_rngs)

    def get_device_details(self, device: str) -> DeviceDetails:
        d = self._device(device)
        return DeviceDetails(
            name=d.name,
            product_type=d.product_type,
            product_category=str(d.product_category),
            serial_number=str(d.serial_num) if d.serial_num else None,
            is_simulated=bool(d.is_simulated),
            analog_input_channels=len(d.ai_physical_chans.channel_names),
            digital_input_lines=len(d.di_lines.channel_names),
            analog_output_channels=len(d.ao_physical_chans.channel_names),
            digital_output_lines=len(d.do_lines.channel_names),
            max_single_channel_rate_hz=float(d.ai_max_single_chan_rate),
            max_multi_channel_rate_hz=float(d.ai_max_multi_chan_rate),
            max_analog_output_rate_hz=float(d.ao_max_rate),
            supported_analog_voltage_ranges=self._voltage_ranges(d),
            supported_analog_output_voltage_ranges=self._output_voltage_ranges(d),
            terminals=list(d.terminals),
        )

    @staticmethod
    def _enum_name(value: Any) -> str:
        return getattr(value, "name", str(value).split(".")[-1])

    def list_physical_channels(self, device: str) -> list[PhysicalChannel]:
        d = self._device(device)
        result: list[PhysicalChannel] = []
        for name in d.ai_physical_chans.channel_names:
            physical = d.ai_physical_chans[name]
            terminal_configs = []
            for item in physical.ai_term_cfgs:
                translated = _TERMINAL_CONFIGURATION_BY_DRIVER_NAME.get(self._enum_name(item))
                if translated is not None and translated not in terminal_configs:
                    terminal_configs.append(translated)
            result.append(
                PhysicalChannel(
                    name=name, channel_type=ChannelType.ANALOG_INPUT, supported_terminal_configurations=terminal_configs
                )
            )
        result.extend(PhysicalChannel(name=n, channel_type=ChannelType.DIGITAL_INPUT) for n in d.di_lines.channel_names)
        result.extend(
            PhysicalChannel(name=n, channel_type=ChannelType.ANALOG_OUTPUT) for n in d.ao_physical_chans.channel_names
        )
        result.extend(
            PhysicalChannel(name=n, channel_type=ChannelType.DIGITAL_OUTPUT) for n in d.do_lines.channel_names
        )
        return result

    def self_test_device(self, device: str) -> str:
        self._device(device).self_test_device()
        return "NI-DAQmx device self-test completed without an error."

    def _close_task(self, task: Any) -> Exception | None:
        try:
            task.stop()
        except Exception as exc:
            # Stop can legitimately fail for a task that never started; close remains mandatory.
            _ = exc
        try:
            task.close()
        except Exception as exc:
            return exc
        return None

    def _validate_analog_capabilities(self, request: AnalogAcquisitionRequest) -> None:
        device = self._device(request.device)
        available_channels = set(device.ai_physical_chans.channel_names)
        for channel_name in request.channels:
            if channel_name not in available_channels:
                raise safety_error(
                    "ANALOG_CHANNEL_UNAVAILABLE",
                    "analog input channel is not present on the selected device",
                    channel=channel_name,
                )

            if request.terminal_configuration is not TerminalConfiguration.DEFAULT:
                supported = {self._enum_name(item) for item in device.ai_physical_chans[channel_name].ai_term_cfgs}
                requested = _DRIVER_TERMINAL_NAMES[request.terminal_configuration]
                if requested not in supported:
                    raise safety_error(
                        "TERMINAL_CONFIGURATION_UNSUPPORTED",
                        "terminal configuration is not supported by the selected analog input channel",
                        channel=channel_name,
                        requested=request.terminal_configuration.value,
                        supported=sorted(supported),
                    )

        ranges = self._voltage_ranges(device)
        range_is_supported = any(
            math.isclose(request.minimum_voltage, item.minimum_voltage, rel_tol=0, abs_tol=1e-12)
            and math.isclose(request.maximum_voltage, item.maximum_voltage, rel_tol=0, abs_tol=1e-12)
            for item in ranges
        )
        if not range_is_supported:
            raise safety_error(
                "VOLTAGE_RANGE_UNSUPPORTED",
                "voltage bounds must exactly match a range reported by the selected NI-DAQmx device",
                requested=f"{request.minimum_voltage}..{request.maximum_voltage}",
                supported=[f"{item.minimum_voltage}..{item.maximum_voltage}" for item in ranges],
            )

        maximum_rate = (
            float(device.ai_max_single_chan_rate)
            if len(request.channels) == 1
            else float(device.ai_max_multi_chan_rate)
        )
        if request.sample_rate_hz > maximum_rate:
            raise safety_error(
                "DEVICE_SAMPLE_RATE_LIMIT",
                "sample rate exceeds the selected device's NI-DAQmx-reported limit",
                requested=request.sample_rate_hz,
                maximum=maximum_rate,
            )

        if request.trigger_source is not None and request.trigger_source not in set(device.terminals):
            raise safety_error(
                "TRIGGER_UNAVAILABLE",
                "trigger terminal is not present on the selected device",
                trigger_source=request.trigger_source,
            )

    def _validate_digital_capabilities(self, request: DigitalReadRequest) -> None:
        available_lines = set(self._device(request.device).di_lines.channel_names)
        missing = [line for line in request.lines if line not in available_lines]
        if missing:
            raise safety_error(
                "DIGITAL_LINE_UNAVAILABLE",
                "digital input line is not present on the selected device",
                lines=missing,
            )

    def acquire_analog(self, request: AnalogAcquisitionRequest) -> AcquisitionData:
        n = self._require()
        c = n.constants
        task = None
        started = datetime.now(timezone.utc)
        try:
            self._validate_analog_capabilities(request)
            task = n.Task()
            term = getattr(c.TerminalConfiguration, _DRIVER_TERMINAL_NAMES[request.terminal_configuration])
            for channel in request.channels:
                task.ai_channels.add_ai_voltage_chan(
                    channel,
                    terminal_config=term,
                    min_val=request.minimum_voltage,
                    max_val=request.maximum_voltage,
                    units=c.VoltageUnits.VOLTS,
                )
            task.timing.cfg_samp_clk_timing(
                request.sample_rate_hz,
                sample_mode=c.AcquisitionType.FINITE,
                samps_per_chan=int(request.sample_count or 0),
            )
            if request.trigger_source:
                edge = getattr(c.Edge, request.trigger_edge.value)
                task.triggers.start_trigger.cfg_dig_edge_start_trig(request.trigger_source, edge)
            raw = task.read(
                number_of_samples_per_channel=int(request.sample_count or 0),
                timeout=float(request.duration_seconds or 0) + 5.0,
            )
            rows = [raw] if len(request.channels) == 1 else raw
            values = {channel: [float(v) for v in rows[i]] for i, channel in enumerate(request.channels)}
            return AcquisitionData(
                device=request.device,
                sample_rate_hz=request.sample_rate_hz,
                sample_count_per_channel=int(request.sample_count or 0),
                started_at=started,
                completed_at=datetime.now(timezone.utc),
                values=values,
            )
        finally:
            if task is not None:
                active_error = sys.exc_info()[0] is not None
                cleanup_error = self._close_task(task)
                if cleanup_error is not None and not active_error:
                    raise cleanup_error

    def read_digital(self, request: DigitalReadRequest) -> dict[str, bool]:
        n = self._require()
        task = None
        try:
            self._validate_digital_capabilities(request)
            task = n.Task()
            for line in request.lines:
                task.di_channels.add_di_chan(line, line_grouping=n.constants.LineGrouping.CHAN_PER_LINE)
            raw = task.read()
            if len(request.lines) == 1:
                raw = [raw]
            return {line: bool(raw[i]) for i, line in enumerate(request.lines)}
        finally:
            if task is not None:
                active_error = sys.exc_info()[0] is not None
                cleanup_error = self._close_task(task)
                if cleanup_error is not None and not active_error:
                    raise cleanup_error

    def _analog_output_range(
        self, device_name: str, channels: list[str], values: list[float], safe_state_voltage: float
    ) -> AnalogVoltageRange:
        device = self._device(device_name)
        available = set(device.ao_physical_chans.channel_names)
        missing = [channel for channel in channels if channel not in available]
        if missing:
            raise safety_error(
                "ANALOG_OUTPUT_CHANNEL_UNAVAILABLE",
                "analog output channel is not present on the selected device",
                channels=missing,
            )
        low = min([*values, safe_state_voltage])
        high = max([*values, safe_state_voltage])
        candidates = [
            item
            for item in self._output_voltage_ranges(device)
            if item.minimum_voltage <= low and item.maximum_voltage >= high
        ]
        if not candidates:
            raise safety_error(
                "ANALOG_OUTPUT_RANGE_UNSUPPORTED",
                "commanded values and safe state do not fit a range reported by the selected device",
                minimum=low,
                maximum=high,
            )
        return min(candidates, key=lambda item: item.maximum_voltage - item.minimum_voltage)

    def _validate_output_rate(self, device_name: str, sample_rate_hz: float) -> None:
        maximum = float(self._device(device_name).ao_max_rate)
        if sample_rate_hz > maximum:
            raise safety_error(
                "DEVICE_OUTPUT_SAMPLE_RATE_LIMIT",
                "output sample rate exceeds the selected device's NI-DAQmx-reported limit",
                requested=sample_rate_hz,
                maximum=maximum,
            )

    def _validate_digital_output_capabilities(self, request: DigitalOutputRequest) -> None:
        available = set(self._device(request.device).do_lines.channel_names)
        missing = [line for line in request.states if line not in available]
        if missing:
            raise safety_error(
                "DIGITAL_OUTPUT_LINE_UNAVAILABLE",
                "digital output line is not present on the selected device",
                lines=missing,
            )

    @staticmethod
    def _single_or_multiple(values: list[Any]) -> Any:
        return values[0] if len(values) == 1 else values

    def _restore_analog_outputs(self, device: str, channels: list[str], safe_state_voltage: float) -> Exception | None:
        n = self._require()
        task = None
        error: Exception | None = None
        try:
            selected_range = self._analog_output_range(device, channels, [], safe_state_voltage)
            task = n.Task()
            for channel in channels:
                task.ao_channels.add_ao_voltage_chan(
                    channel,
                    min_val=selected_range.minimum_voltage,
                    max_val=selected_range.maximum_voltage,
                    units=n.constants.VoltageUnits.VOLTS,
                )
            safe_values = self._single_or_multiple([safe_state_voltage] * len(channels))
            task.write(safe_values, auto_start=True, timeout=5.0)
        except Exception as exc:
            error = exc
        finally:
            if task is not None:
                close_error = self._close_task(task)
                if error is None:
                    error = close_error
        return error

    def write_analog_static(self, request: AnalogStaticOutputRequest, safe_state_voltage: float) -> OutputExecutionData:
        n = self._require()
        channels = list(request.values)
        selected_range = self._analog_output_range(
            request.device, channels, [float(value) for value in request.values.values()], safe_state_voltage
        )
        task = None
        primary: BaseException | None = None
        cleanup: Exception | None = None
        started = datetime.now(timezone.utc)
        try:
            task = n.Task()
            for channel in channels:
                task.ao_channels.add_ao_voltage_chan(
                    channel,
                    min_val=selected_range.minimum_voltage,
                    max_val=selected_range.maximum_voltage,
                    units=n.constants.VoltageUnits.VOLTS,
                )
            task.write(self._single_or_multiple(list(request.values.values())), auto_start=True, timeout=5.0)
            time.sleep(request.hold_seconds)
        except BaseException as exc:
            primary = exc
        finally:
            if task is not None:
                try:
                    safe_values = self._single_or_multiple([safe_state_voltage] * len(channels))
                    task.write(safe_values, auto_start=True, timeout=5.0)
                except Exception as exc:
                    cleanup = exc
                close_error = self._close_task(task)
                if cleanup is None:
                    cleanup = close_error
        if cleanup is not None:
            raise output_cleanup_error(cleanup, primary)
        if primary is not None:
            raise primary
        return OutputExecutionData(
            device=request.device,
            operation=OutputOperation.ANALOG_STATIC,
            channels=channels,
            started_at=started,
            completed_at=datetime.now(timezone.utc),
            safe_state_restored=True,
        )

    def generate_analog(
        self, request: AnalogWaveformOutputRequest, values: dict[str, list[float]], safe_state_voltage: float
    ) -> OutputExecutionData:
        n = self._require()
        channels = list(values)
        flattened = [value for samples in values.values() for value in samples]
        selected_range = self._analog_output_range(request.device, channels, flattened, safe_state_voltage)
        self._validate_output_rate(request.device, request.sample_rate_hz)
        task = None
        primary: BaseException | None = None
        cleanup: Exception | None = None
        started = datetime.now(timezone.utc)
        try:
            task = n.Task()
            for channel in channels:
                task.ao_channels.add_ao_voltage_chan(
                    channel,
                    min_val=selected_range.minimum_voltage,
                    max_val=selected_range.maximum_voltage,
                    units=n.constants.VoltageUnits.VOLTS,
                )
            task.timing.cfg_samp_clk_timing(
                request.sample_rate_hz,
                sample_mode=n.constants.AcquisitionType.FINITE,
                samps_per_chan=int(request.sample_count or 0),
            )
            task.out_stream.regen_mode = n.constants.RegenerationMode.DONT_ALLOW_REGENERATION
            payload: Any = values[channels[0]] if len(channels) == 1 else [values[channel] for channel in channels]
            task.write(payload, auto_start=False, timeout=5.0)
            task.start()
            task.wait_until_done(timeout=float(request.duration_seconds or 0) + 5.0)
        except BaseException as exc:
            primary = exc
        finally:
            if task is not None:
                cleanup = self._close_task(task)
                restore_error = self._restore_analog_outputs(request.device, channels, safe_state_voltage)
                if restore_error is not None:
                    cleanup = restore_error
        if cleanup is not None:
            raise output_cleanup_error(cleanup, primary)
        if primary is not None:
            raise primary
        return OutputExecutionData(
            device=request.device,
            operation=OutputOperation.ANALOG_WAVEFORM,
            channels=channels,
            started_at=started,
            completed_at=datetime.now(timezone.utc),
            safe_state_restored=True,
        )

    def write_digital(self, request: DigitalOutputRequest, safe_state: bool) -> OutputExecutionData:
        n = self._require()
        self._validate_digital_output_capabilities(request)
        channels = list(request.states)
        task = None
        primary: BaseException | None = None
        cleanup: Exception | None = None
        started = datetime.now(timezone.utc)
        try:
            task = n.Task()
            for channel in channels:
                task.do_channels.add_do_chan(channel, line_grouping=n.constants.LineGrouping.CHAN_PER_LINE)
            task.write(self._single_or_multiple(list(request.states.values())), auto_start=True, timeout=5.0)
            time.sleep(request.hold_seconds)
        except BaseException as exc:
            primary = exc
        finally:
            if task is not None:
                try:
                    safe_values = self._single_or_multiple([safe_state] * len(channels))
                    task.write(safe_values, auto_start=True, timeout=5.0)
                except Exception as exc:
                    cleanup = exc
                close_error = self._close_task(task)
                if cleanup is None:
                    cleanup = close_error
        if cleanup is not None:
            raise output_cleanup_error(cleanup, primary)
        if primary is not None:
            raise primary
        return OutputExecutionData(
            device=request.device,
            operation=OutputOperation.DIGITAL_STATIC,
            channels=channels,
            started_at=started,
            completed_at=datetime.now(timezone.utc),
            safe_state_restored=True,
        )
