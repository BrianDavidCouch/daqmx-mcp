from types import SimpleNamespace

import pytest

from daqmx_mcp.backends.local import LocalDaqmxBackend
from daqmx_mcp.errors import DaqmxMcpError
from daqmx_mcp.models.domain import (
    AnalogAcquisitionRequest,
    AnalogStaticOutputRequest,
    AnalogWaveformChannel,
    AnalogWaveformOutputRequest,
    DigitalOutputRequest,
    TerminalConfiguration,
)


class FakeTask:
    def __init__(self, fail_close=False):
        self.added_channel_kwargs = []
        self.ai_channels = SimpleNamespace(add_ai_voltage_chan=lambda *a, **k: self.added_channel_kwargs.append(k))
        self.timing = SimpleNamespace(cfg_samp_clk_timing=lambda *a, **k: None)
        self.triggers = SimpleNamespace(start_trigger=SimpleNamespace(cfg_dig_edge_start_trig=lambda *a, **k: None))
        self.stopped = False
        self.closed = False
        self.fail_close = fail_close

    def read(self, **kwargs):
        raise RuntimeError("simulated read failure")

    def stop(self):
        self.stopped = True

    def close(self):
        self.closed = True
        if self.fail_close:
            raise RuntimeError("simulated close failure")


class FakeChannelCollection:
    channel_names = ["Dev/ai0"]

    def __getitem__(self, name):
        assert name == "Dev/ai0"
        return SimpleNamespace(ai_term_cfgs=[SimpleNamespace(name="RSE"), SimpleNamespace(name="DIFF")])


def fake_module(task, constants):
    device = SimpleNamespace(
        ai_physical_chans=FakeChannelCollection(),
        ai_voltage_rngs=[-10.0, 10.0],
        ai_max_single_chan_rate=1000.0,
        ai_max_multi_chan_rate=500.0,
        terminals=["/Dev/PFI0"],
    )
    system = SimpleNamespace(devices={"Dev": device})
    return SimpleNamespace(
        Task=lambda: task,
        constants=constants,
        system=SimpleNamespace(System=SimpleNamespace(local=lambda: system)),
    )


def test_acquisition_failure_stops_and_closes_task():
    task = FakeTask()
    constants = SimpleNamespace(
        TerminalConfiguration=SimpleNamespace(DEFAULT=object()),
        VoltageUnits=SimpleNamespace(VOLTS=object()),
        AcquisitionType=SimpleNamespace(FINITE=object()),
        Edge=SimpleNamespace(RISING=object()),
    )
    backend = LocalDaqmxBackend(fake_module(task, constants))
    request = AnalogAcquisitionRequest(
        device="Dev", channels=["Dev/ai0"], sample_rate_hz=10, sample_count=2, duration_seconds=0.2
    )
    with pytest.raises(RuntimeError, match="simulated"):
        backend.acquire_analog(request)
    assert task.stopped and task.closed


def test_read_error_is_not_masked_by_close_error():
    task = FakeTask(fail_close=True)
    constants = SimpleNamespace(
        TerminalConfiguration=SimpleNamespace(DEFAULT=object()),
        VoltageUnits=SimpleNamespace(VOLTS=object()),
        AcquisitionType=SimpleNamespace(FINITE=object()),
        Edge=SimpleNamespace(RISING=object()),
    )
    backend = LocalDaqmxBackend(fake_module(task, constants))
    request = AnalogAcquisitionRequest(
        device="Dev", channels=["Dev/ai0"], sample_rate_hz=10, sample_count=2, duration_seconds=0.2
    )
    with pytest.raises(RuntimeError, match="simulated read failure"):
        backend.acquire_analog(request)
    assert task.closed


def test_public_differential_mode_maps_to_nidaqmx_diff_enum():
    task = FakeTask()
    differential = object()
    constants = SimpleNamespace(
        TerminalConfiguration=SimpleNamespace(DIFF=differential),
        VoltageUnits=SimpleNamespace(VOLTS=object()),
        AcquisitionType=SimpleNamespace(FINITE=object()),
        Edge=SimpleNamespace(RISING=object()),
    )
    backend = LocalDaqmxBackend(fake_module(task, constants))
    request = AnalogAcquisitionRequest(
        device="Dev",
        channels=["Dev/ai0"],
        sample_rate_hz=10,
        sample_count=2,
        duration_seconds=0.2,
        terminal_configuration=TerminalConfiguration.DIFFERENTIAL,
    )
    with pytest.raises(RuntimeError, match="simulated read failure"):
        backend.acquire_analog(request)
    assert task.added_channel_kwargs[0]["terminal_config"] is differential


class OutputFakeTask:
    def __init__(self, *, fail_write_at=None, fail_wait=False):
        self.analog_channels = []
        self.digital_channels = []
        self.ao_channels = SimpleNamespace(add_ao_voltage_chan=lambda name, **kwargs: self.analog_channels.append(name))
        self.do_channels = SimpleNamespace(add_do_chan=lambda name, **kwargs: self.digital_channels.append(name))
        self.timing = SimpleNamespace(cfg_samp_clk_timing=lambda *args, **kwargs: None)
        self.out_stream = SimpleNamespace(regen_mode=None)
        self.writes = []
        self.fail_write_at = fail_write_at
        self.fail_wait = fail_wait
        self.started = False
        self.stopped = False
        self.closed = False

    def write(self, values, **kwargs):
        self.writes.append(values)
        if self.fail_write_at == len(self.writes):
            raise RuntimeError(f"write failure {self.fail_write_at}")
        return 1

    def start(self):
        self.started = True

    def wait_until_done(self, **kwargs):
        if self.fail_wait:
            raise RuntimeError("waveform wait failure")

    def stop(self):
        self.stopped = True

    def close(self):
        self.closed = True


def fake_output_module(tasks):
    queue = iter(tasks)
    device = SimpleNamespace(
        ao_physical_chans=SimpleNamespace(channel_names=["Dev/ao0"]),
        ao_voltage_rngs=[-5.0, 5.0, -10.0, 10.0],
        ao_max_rate=1000.0,
        do_lines=SimpleNamespace(channel_names=["Dev/port0/line0"]),
    )
    constants = SimpleNamespace(
        VoltageUnits=SimpleNamespace(VOLTS=object()),
        AcquisitionType=SimpleNamespace(FINITE=object()),
        RegenerationMode=SimpleNamespace(DONT_ALLOW_REGENERATION=object()),
        LineGrouping=SimpleNamespace(CHAN_PER_LINE=object()),
    )
    return SimpleNamespace(
        Task=lambda: next(queue),
        constants=constants,
        system=SimpleNamespace(System=SimpleNamespace(local=lambda: SimpleNamespace(devices={"Dev": device}))),
    )


def test_static_analog_output_failure_still_writes_safe_state_and_closes(monkeypatch):
    monkeypatch.setattr("daqmx_mcp.backends.local.time.sleep", lambda seconds: None)
    task = OutputFakeTask(fail_write_at=1)
    backend = LocalDaqmxBackend(fake_output_module([task]))
    request = AnalogStaticOutputRequest(device="Dev", values={"Dev/ao0": 1.5}, hold_seconds=0.1, confirm_output=True)

    with pytest.raises(RuntimeError, match="write failure 1"):
        backend.write_analog_static(request, 0.0)

    assert task.writes == [1.5, 0.0]
    assert task.stopped and task.closed


def test_static_analog_output_cancellation_still_writes_safe_state_and_closes(monkeypatch):
    def cancel_during_hold(seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr("daqmx_mcp.backends.local.time.sleep", cancel_during_hold)
    task = OutputFakeTask()
    backend = LocalDaqmxBackend(fake_output_module([task]))
    request = AnalogStaticOutputRequest(device="Dev", values={"Dev/ao0": 1.5}, hold_seconds=0.1, confirm_output=True)

    with pytest.raises(KeyboardInterrupt):
        backend.write_analog_static(request, 0.0)

    assert task.writes == [1.5, 0.0]
    assert task.stopped and task.closed


def test_static_output_safe_state_failure_is_critical_structured_error(monkeypatch):
    monkeypatch.setattr("daqmx_mcp.backends.local.time.sleep", lambda seconds: None)
    task = OutputFakeTask(fail_write_at=2)
    backend = LocalDaqmxBackend(fake_output_module([task]))
    request = AnalogStaticOutputRequest(device="Dev", values={"Dev/ao0": 1.5}, hold_seconds=0.1, confirm_output=True)

    with pytest.raises(DaqmxMcpError) as captured:
        backend.write_analog_static(request, 0.0)

    assert captured.value.info.code == "OUTPUT_SAFE_STATE_FAILED"
    assert task.closed


def test_waveform_failure_closes_generation_task_and_uses_new_task_for_safe_state():
    waveform_task = OutputFakeTask(fail_wait=True)
    safe_task = OutputFakeTask()
    module = fake_output_module([waveform_task, safe_task])
    backend = LocalDaqmxBackend(module)
    request = AnalogWaveformOutputRequest(
        device="Dev",
        waveforms=[AnalogWaveformChannel(channel="Dev/ao0", amplitude_voltage=1.0, frequency_hz=5.0)],
        sample_rate_hz=100.0,
        sample_count=20,
        duration_seconds=0.2,
        confirm_output=True,
    )

    with pytest.raises(RuntimeError, match="waveform wait failure"):
        backend.generate_analog(request, {"Dev/ao0": [0.0] * 20}, 0.0)

    assert waveform_task.started and waveform_task.closed
    assert waveform_task.out_stream.regen_mode is module.constants.RegenerationMode.DONT_ALLOW_REGENERATION
    assert safe_task.writes == [0.0]
    assert safe_task.closed


def test_digital_output_failure_restores_configured_safe_state(monkeypatch):
    monkeypatch.setattr("daqmx_mcp.backends.local.time.sleep", lambda seconds: None)
    task = OutputFakeTask(fail_write_at=1)
    backend = LocalDaqmxBackend(fake_output_module([task]))
    request = DigitalOutputRequest(
        device="Dev", states={"Dev/port0/line0": True}, hold_seconds=0.1, confirm_output=True
    )

    with pytest.raises(RuntimeError, match="write failure 1"):
        backend.write_digital(request, False)

    assert task.writes == [True, False]
    assert task.closed
