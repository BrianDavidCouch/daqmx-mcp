from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChannelType(str, Enum):
    ANALOG_INPUT = "analog_input"
    DIGITAL_INPUT = "digital_input"
    ANALOG_OUTPUT = "analog_output"
    DIGITAL_OUTPUT = "digital_output"


class TerminalConfiguration(str, Enum):
    DEFAULT = "DEFAULT"
    RSE = "RSE"
    NRSE = "NRSE"
    DIFFERENTIAL = "DIFFERENTIAL"
    PSEUDODIFFERENTIAL = "PSEUDODIFFERENTIAL"


class TriggerEdge(str, Enum):
    RISING = "RISING"
    FALLING = "FALLING"


class RecordingFormat(str, Enum):
    TDMS = "tdms"
    CSV = "csv"


class WaveformShape(str, Enum):
    SINE = "sine"
    SQUARE = "square"
    TRIANGLE = "triangle"


class OutputOperation(str, Enum):
    ANALOG_STATIC = "analog_static"
    ANALOG_WAVEFORM = "analog_waveform"
    DIGITAL_STATIC = "digital_static"


class ErrorInfo(StrictModel):
    code: str
    message: str
    category: str
    retryable: bool = False
    daqmx_error_code: int | None = None
    daqmx_message: str | None = None
    details: dict[str, str | int | float | bool | list[str] | None] = Field(default_factory=dict)
    suggested_actions: list[str] = Field(default_factory=list)


class BackendStatus(StrictModel):
    name: str
    available: bool
    driver_version: str | None = None
    dependency_version: str | None = None
    detail: str


class ServerStatus(StrictModel):
    ok: bool = True
    project: str = "daqmx-mcp"
    version: str = "0.2.0"
    independent_community_project: bool = True
    backend: BackendStatus
    limits: dict[str, int | float]
    allowlist: dict[str, int | bool]
    warnings: list[str]


class DeviceSummary(StrictModel):
    name: str
    product_type: str
    serial_number: str | None = None
    is_simulated: bool


class AnalogVoltageRange(StrictModel):
    minimum_voltage: float
    maximum_voltage: float


class DeviceListResult(StrictModel):
    ok: bool
    devices: list[DeviceSummary] = Field(default_factory=list)
    error: ErrorInfo | None = None


class DeviceDetails(StrictModel):
    name: str
    product_type: str
    product_category: str
    serial_number: str | None
    is_simulated: bool
    analog_input_channels: int
    digital_input_lines: int
    analog_output_channels: int = 0
    digital_output_lines: int = 0
    max_single_channel_rate_hz: float | None = None
    max_multi_channel_rate_hz: float | None = None
    max_analog_output_rate_hz: float | None = None
    supported_analog_voltage_ranges: list[AnalogVoltageRange] = Field(default_factory=list)
    supported_analog_output_voltage_ranges: list[AnalogVoltageRange] = Field(default_factory=list)
    terminals: list[str] = Field(default_factory=list)


class DeviceDetailsResult(StrictModel):
    ok: bool
    device: DeviceDetails | None = None
    error: ErrorInfo | None = None


class PhysicalChannel(StrictModel):
    name: str
    channel_type: ChannelType
    supported_terminal_configurations: list[TerminalConfiguration] = Field(default_factory=list)


class ChannelListResult(StrictModel):
    ok: bool
    channels: list[PhysicalChannel] = Field(default_factory=list)
    error: ErrorInfo | None = None


class SelfTestResult(StrictModel):
    ok: bool
    device: str
    passed: bool = False
    message: str
    error: ErrorInfo | None = None


class AnalogAcquisitionRequest(StrictModel):
    device: str
    channels: list[str] = Field(min_length=1)
    sample_rate_hz: float = Field(gt=0)
    sample_count: int | None = Field(default=None, gt=0)
    duration_seconds: float | None = Field(default=None, gt=0)
    terminal_configuration: TerminalConfiguration = TerminalConfiguration.DEFAULT
    minimum_voltage: float = -10.0
    maximum_voltage: float = 10.0
    trigger_source: str | None = None
    trigger_edge: TriggerEdge = TriggerEdge.RISING


class DigitalReadRequest(StrictModel):
    device: str
    lines: list[str] = Field(min_length=1)


class AnalogStaticOutputRequest(StrictModel):
    device: str
    values: dict[str, StrictFloat] = Field(min_length=1)
    hold_seconds: StrictFloat = Field(gt=0)
    confirm_output: StrictBool = False


class AnalogWaveformChannel(StrictModel):
    channel: str
    shape: WaveformShape = WaveformShape.SINE
    amplitude_voltage: StrictFloat = Field(gt=0)
    offset_voltage: StrictFloat = 0.0
    frequency_hz: StrictFloat = Field(gt=0)
    phase_degrees: StrictFloat = 0.0


class AnalogWaveformOutputRequest(StrictModel):
    device: str
    waveforms: list[AnalogWaveformChannel] = Field(min_length=1)
    sample_rate_hz: StrictFloat = Field(gt=0)
    sample_count: StrictInt | None = Field(default=None, gt=0)
    duration_seconds: StrictFloat | None = Field(default=None, gt=0)
    confirm_output: StrictBool = False


class DigitalOutputRequest(StrictModel):
    device: str
    states: dict[str, StrictBool] = Field(min_length=1)
    hold_seconds: StrictFloat = Field(gt=0)
    confirm_output: StrictBool = False


class ChannelStatistics(StrictModel):
    channel: str
    units: str
    sample_count: int
    minimum: float
    maximum: float
    mean: float
    rms: float
    standard_deviation: float


class AcquisitionData(StrictModel):
    device: str
    sample_rate_hz: float
    sample_count_per_channel: int
    started_at: datetime
    completed_at: datetime
    values: dict[str, list[float]]


class OutputExecutionData(StrictModel):
    device: str
    operation: OutputOperation
    channels: list[str]
    started_at: datetime
    completed_at: datetime
    safe_state_restored: bool


class AcquisitionResult(StrictModel):
    ok: bool
    device: str | None = None
    channels: list[str] = Field(default_factory=list)
    sample_rate_hz: float | None = None
    sample_count_per_channel: int | None = None
    duration_seconds: float | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    units: str = "V"
    statistics: list[ChannelStatistics] = Field(default_factory=list)
    preview: dict[str, list[float]] = Field(default_factory=dict)
    preview_truncated: bool = False
    warnings: list[str] = Field(default_factory=list)
    error: ErrorInfo | None = None


class DigitalReadResult(StrictModel):
    ok: bool
    device: str | None = None
    values: dict[str, bool] = Field(default_factory=dict)
    read_at: datetime | None = None
    error: ErrorInfo | None = None


class RecordingResult(StrictModel):
    ok: bool
    acquisition: AcquisitionResult | None = None
    path: Path | None = None
    format: RecordingFormat | None = None
    bytes_written: int | None = None
    error: ErrorInfo | None = None


class OutputResult(StrictModel):
    ok: bool
    operation: OutputOperation | None = None
    device: str | None = None
    channels: list[str] = Field(default_factory=list)
    sample_rate_hz: float | None = None
    sample_count_per_channel: int | None = None
    duration_seconds: float | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    commanded_values: dict[str, float | bool] = Field(default_factory=dict)
    statistics: list[ChannelStatistics] = Field(default_factory=list)
    preview: dict[str, list[float]] = Field(default_factory=dict)
    preview_truncated: bool = False
    safe_state_restored: bool | None = None
    warnings: list[str] = Field(default_factory=list)
    error: ErrorInfo | None = None


class ErrorExplanation(StrictModel):
    ok: bool = True
    supplied_code: int | None = None
    supplied_message: str
    category: str
    explanation: str
    suggested_actions: list[str]
    warning: str
