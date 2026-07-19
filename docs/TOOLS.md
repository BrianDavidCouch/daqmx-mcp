# Tool reference

All results are structured. Operational failures return `ok: false` with an error code/category, original DAQmx code/message when present, details, and suggested actions.

- `get_server_status`: backend/package/driver readiness, active limits, allowlist counts, safety warnings.
- `list_devices`: allowed devices only.
- `get_device_details(device)`: read-only identity and selected capabilities.
- `list_physical_channels(device, channel_type?)`: separately allowed AI, DI, AO, and DO channels plus reported AI terminal configurations.
- `self_test_device(device)`: brief DAQmx device-resource test; not an electrical safety test.
- `acquire_analog_voltage(...)`: finite voltage acquisition, statistics, and bounded preview.
- `read_digital_inputs(device, lines)`: one software-timed boolean sample per explicit line.
- `record_analog_voltage(..., filename, format)`: finite acquisition plus a new TDMS/CSV file and summary.
- `set_analog_outputs(device, values, hold_seconds, confirm_output)`: explicit static voltages for a bounded hold, followed by configured safe voltage.
- `generate_analog_output(device, waveforms, rate, count|duration, confirm_output)`: finite sine/square/triangle generation with regeneration disabled, followed by configured safe voltage.
- `set_digital_outputs(device, states, hold_seconds, confirm_output)`: explicit line states for a bounded hold, followed by configured safe state.
- `explain_daqmx_error(message, code?)`: curated explanation that preserves the supplied error.

Analog statistics are minimum, maximum, arithmetic mean, RMS, population standard deviation, units, and sample count. The server returns host start/completion timestamps; it does not claim sample-level hardware timestamps.

Output tools are annotated as destructive, are never read-only or idempotent, and require `output_enabled`, a separate output allowlist, strict numeric/boolean types, and `confirm_output=true`. Their previews and statistics describe commanded waveform samples, not independently measured outputs. See [Output safety and examples](OUTPUTS.md).
