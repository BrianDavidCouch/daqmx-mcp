from __future__ import annotations

import math
import statistics

from daqmx_mcp.models.domain import ChannelStatistics


def summarize(channel: str, values: list[float]) -> ChannelStatistics:
    if not values:
        raise ValueError("cannot summarize an empty acquisition")
    mean = statistics.fmean(values)
    return ChannelStatistics(
        channel=channel,
        units="V",
        sample_count=len(values),
        minimum=min(values),
        maximum=max(values),
        mean=mean,
        rms=math.sqrt(statistics.fmean(v * v for v in values)),
        standard_deviation=statistics.pstdev(values),
    )
