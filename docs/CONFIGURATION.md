# Configuration and allowlists

Configuration is a strict JSON object. Unknown keys and inconsistent allowlists stop startup. Resolution order is defaults, JSON file, then `DAQMX_MCP_*` environment overrides. Relative recording and audit paths resolve beside the selected config file; without a file they resolve from the server working directory.

Use `config.example.json` for mock mode. For local hardware, copy it, change `backend` to `local`, and replace both allowlists with names you verified in NI MAX. An empty or mismatched allowlist denies hardware access. Never use discovered names automatically without operator review.

| Key | Conservative default |
|---|---:|
| `backend` | `mock` |
| `allowed_devices` | mock device only |
| `allowed_channels` | four mock inputs only |
| `maximum_sample_rate_hz` | 10,000 |
| `maximum_finite_samples` | 100,000 per channel |
| `maximum_acquisition_duration_seconds` | 30 |
| `maximum_channels_per_request` | 4 |
| `maximum_mcp_response_samples` | 20 per channel |
| `recording_directory` | `recordings` |
| `allowed_recording_formats` | `tdms`, `csv` |
| `audit_log_location` | `logs/daqmx-mcp-audit.jsonl` |
| `audit_log_verbosity` | `normal` |

List environment values use JSON arrays, for example `DAQMX_MCP_ALLOWED_DEVICES='["MyDevice"]'`. Paths and device names are intentionally not embedded in the Codex plugin.
