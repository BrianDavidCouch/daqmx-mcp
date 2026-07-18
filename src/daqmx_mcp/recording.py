from __future__ import annotations

import csv
import os
import tempfile
from pathlib import Path

from daqmx_mcp.models.domain import AcquisitionData, RecordingFormat


def write_recording(path: Path, format: RecordingFormat, data: AcquisitionData) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w" if format is RecordingFormat.CSV else "w+b",
            encoding="utf-8" if format is RecordingFormat.CSV else None,
            newline="" if format is RecordingFormat.CSV else None,
            prefix=f".{path.name}.",
            suffix=".partial",
            dir=path.parent,
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            if format is RecordingFormat.CSV:
                writer = csv.writer(handle)
                writer.writerow(["sample_index", "time_seconds", *data.values.keys()])
                channels = list(data.values.values())
                for index in range(data.sample_count_per_channel):
                    writer.writerow([index, index / data.sample_rate_hz, *(values[index] for values in channels)])
            else:
                from nptdms import ChannelObject, TdmsWriter  # type: ignore[import-untyped]

                props = {
                    "unit_string": "V",
                    "wf_increment": 1.0 / data.sample_rate_hz,
                    # TDMS timestamps are UTC but do not encode a timezone offset.
                    "wf_start_time": data.started_at.replace(tzinfo=None),
                    "wf_start_offset": 0.0,
                }
                with TdmsWriter(handle) as writer:
                    writer.write_segment(
                        [
                            ChannelObject("AnalogInput", channel, values, properties=props)
                            for channel, values in data.values.items()
                        ]
                    )
        assert temporary is not None
        # A same-directory hard link publishes the complete file atomically and
        # fails if another process created the destination after validation.
        os.link(temporary, path)
        temporary.unlink()
        return path.stat().st_size
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
