from types import SimpleNamespace

import pytest

from daqmx_mcp.backends.local import LocalDaqmxBackend
from daqmx_mcp.models.domain import AnalogAcquisitionRequest, TerminalConfiguration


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
