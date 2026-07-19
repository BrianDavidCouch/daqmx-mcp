# Configuration and allowlists

Configuration is a strict JSON object. Unknown keys and inconsistent allowlists stop startup. Resolution order is defaults, JSON file, then `DAQMX_MCP_*` environment overrides. Relative recording and audit paths resolve beside the selected config file; without a file they resolve from the server working directory.

Use `config.example.json` for read-only mock mode. `config.output-mock.example.json` explicitly enables mock outputs without physical hardware. For local hardware, copy the read-only example, change `backend` to `local`, and replace input allowlists with names verified in NI MAX or Hardware Configuration Utility. Enable outputs only after a separate review, using exact names in `allowed_output_channels`. Empty, mismatched, or incorrectly associated allowlists fail closed. Never use discovered names automatically without operator review.

| Key | Conservative default |
|---|---:|
| `backend` | `mock` |
| `allowed_devices` | mock device only |
| `allowed_channels` | four mock inputs only |
| `output_enabled` | `false` |
| `allowed_output_channels` | empty |
| `maximum_sample_rate_hz` | 10,000 |
| `maximum_finite_samples` | 100,000 per channel |
| `maximum_acquisition_duration_seconds` | 30 |
| `maximum_channels_per_request` | 4 |
| `maximum_mcp_response_samples` | 20 per channel |
| `minimum_analog_output_voltage` | -5 V |
| `maximum_analog_output_voltage` | +5 V |
| `analog_output_safe_state_voltage` | 0 V |
| `digital_output_safe_state` | `false` |
| `maximum_output_sample_rate_hz` | 10,000 |
| `maximum_output_finite_samples` | 10,000 per channel |
| `maximum_output_duration_seconds` | 5 |
| `maximum_output_hold_seconds` | 1 |
| `maximum_output_channels_per_request` | 2 |
| `minimum_waveform_samples_per_cycle` | 10 |
| `recording_directory` | `recordings` |
| `allowed_recording_formats` | `tdms`, `csv` |
| `audit_log_location` | `logs/daqmx-mcp-audit.jsonl` |
| `audit_log_verbosity` | `normal` |

List environment values use JSON arrays, for example `DAQMX_MCP_ALLOWED_DEVICES='["MyDevice"]'`. Boolean environment values accept only `true`, `false`, `1`, or `0`. Paths and device names are intentionally not embedded in the Codex plugin.

`output_enabled=true` with an empty output allowlist is a startup error. The safe analog voltage must remain inside the configured analog-output voltage bounds. These limits are server policy; NI-DAQmx-reported device/channel capability checks are applied again before creating a task.
