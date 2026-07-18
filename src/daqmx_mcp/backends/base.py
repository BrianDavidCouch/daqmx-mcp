from __future__ import annotations

from typing import Protocol

from daqmx_mcp.models.domain import (
    AcquisitionData,
    AnalogAcquisitionRequest,
    BackendStatus,
    DeviceDetails,
    DeviceSummary,
    DigitalReadRequest,
    PhysicalChannel,
)


class DaqBackend(Protocol):
    name: str

    def status(self) -> BackendStatus: ...
    def list_devices(self) -> list[DeviceSummary]: ...
    def get_device_details(self, device: str) -> DeviceDetails: ...
    def list_physical_channels(self, device: str) -> list[PhysicalChannel]: ...
    def self_test_device(self, device: str) -> str: ...
    def acquire_analog(self, request: AnalogAcquisitionRequest) -> AcquisitionData: ...
    def read_digital(self, request: DigitalReadRequest) -> dict[str, bool]: ...
