import pytest

from daqmx_mcp.statistics import summarize


def test_statistics_population_values():
    result = summarize("x", [-1.0, 1.0])
    assert result.mean == 0
    assert result.rms == 1
    assert result.standard_deviation == 1


def test_empty_statistics_rejected():
    with pytest.raises(ValueError):
        summarize("x", [])
