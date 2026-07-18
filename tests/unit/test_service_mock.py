import csv

from nptdms import TdmsFile

from daqmx_mcp.backends import MockDaqBackend
from daqmx_mcp.config import ServerConfig
from daqmx_mcp.models.domain import AnalogAcquisitionRequest, DigitalReadRequest, RecordingFormat
from daqmx_mcp.service import DaqmxService


def service(tmp_path):
    return DaqmxService(
        ServerConfig(recording_directory=tmp_path / "records", audit_log_location=tmp_path / "audit.jsonl"),
        MockDaqBackend(),
    )


def test_all_mock_tool_operations(tmp_path):
    api = service(tmp_path)
    assert api.status().backend.available
    assert [d.name for d in api.list_devices().devices] == ["MockDev1"]
    assert api.get_device_details("MockDev1").ok
    assert len(api.list_channels("MockDev1", None).channels) == 4
    assert api.self_test("MockDev1").passed
    request = AnalogAcquisitionRequest(
        device="MockDev1", channels=["MockDev1/ai0", "MockDev1/ai1"], sample_rate_hz=1000, sample_count=100
    )
    acquisition = api.acquire(request)
    assert acquisition.ok and len(acquisition.statistics) == 2
    assert len(acquisition.preview["MockDev1/ai0"]) == 20
    assert api.digital(DigitalReadRequest(device="MockDev1", lines=["MockDev1/port0/line0"])).ok
    recorded = api.record(request, "capture", RecordingFormat.CSV)
    assert recorded.ok and recorded.path and recorded.path.exists()
    with recorded.path.open() as handle:
        assert next(csv.reader(handle))[:2] == ["sample_index", "time_seconds"]
    assert api.explain_error(-200284, "timeout").category == "timeout"


def test_tdms_recording_is_readable(tmp_path):
    api = service(tmp_path)
    request = AnalogAcquisitionRequest(
        device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=100, sample_count=10
    )
    result = api.record(request, "capture", RecordingFormat.TDMS)
    assert result.ok and result.path
    with TdmsFile.open(result.path) as tdms:
        assert len(tdms["AnalogInput"]["MockDev1/ai0"][:]) == 10


def test_recording_never_overwrites(tmp_path):
    api = service(tmp_path)
    request = AnalogAcquisitionRequest(
        device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=100, sample_count=10
    )
    assert api.record(request, "capture", RecordingFormat.CSV).ok
    second = api.record(request, "capture", RecordingFormat.CSV)
    assert not second.ok
    assert second.error and second.error.code == "RECORDING_EXISTS"


def test_recording_ignores_and_preserves_predictable_partial_name(tmp_path):
    api = service(tmp_path)
    request = AnalogAcquisitionRequest(
        device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=100, sample_count=10
    )
    records = tmp_path / "records"
    records.mkdir()
    sentinel = records / ".capture.csv.partial"
    sentinel.write_text("do not touch", encoding="utf-8")

    result = api.record(request, "capture", RecordingFormat.CSV)

    assert result.ok
    assert sentinel.read_text(encoding="utf-8") == "do not touch"


def test_deterministic_mock(tmp_path):
    api = service(tmp_path)
    request = AnalogAcquisitionRequest(
        device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=100, sample_count=10
    )
    assert api.acquire(request).preview == api.acquire(request).preview


def test_structured_safety_error(tmp_path):
    result = service(tmp_path).acquire(
        AnalogAcquisitionRequest(device="MockDev1", channels=["MockDev1/ai0"], sample_rate_hz=100_000, sample_count=10)
    )
    assert not result.ok
    assert result.error and result.error.category == "safety"
