# Output safety and examples

Output tools drive terminals and can damage equipment or injure people. A qualified person must review device capabilities, wiring, grounding, load ratings, voltage/current limits, emergency isolation, and the configured safe state. A successful DAQmx call confirms only that software completed without a reported error; it does not prove the physical signal or safety of the connected system.

## Gating model

Output is disabled by default. Enabling it requires all of the following:

1. Set `output_enabled` to `true` in operator-controlled configuration.
2. Populate a separate `allowed_output_channels` list with exact reviewed `Device/ao#` and/or `Device/port#/line#` names.
3. Configure voltage, rate, samples, duration, hold, channel-count, waveform-resolution, and safe-state limits.
4. Inspect discovery results and the proposed operation.
5. Set `confirm_output=true` only for the reviewed call.

The server rejects string-to-number/boolean coercion, continuous generation, regeneration, unlisted channels, non-finite values, waveform extrema outside policy, excessive hold/duration/rate/sample count, and waveforms below the configured samples-per-cycle floor.

## Mock example

Start the server with `config.output-mock.example.json`. This configuration can exercise the complete MCP path without driving hardware.

Static analog request:

```json
{
  "device": "MockDev1",
  "values": {"MockDev1/ao0": 1.0},
  "hold_seconds": 0.25,
  "confirm_output": true
}
```

Finite waveform request:

```json
{
  "device": "MockDev1",
  "waveforms": [{
    "channel": "MockDev1/ao0",
    "shape": "sine",
    "amplitude_voltage": 1.0,
    "offset_voltage": 0.0,
    "frequency_hz": 5.0,
    "phase_degrees": 0.0
  }],
  "sample_rate_hz": 200.0,
  "sample_count": 400,
  "confirm_output": true
}
```

Digital request:

```json
{
  "device": "MockDev1",
  "states": {"MockDev1/port1/line0": true},
  "hold_seconds": 0.25,
  "confirm_output": true
}
```

## Cleanup semantics

Static operations write the requested state, hold for a bounded time, write the configured safe state, then stop and close the task. Finite analog generation configures finite sample timing, explicitly disables regeneration, waits for completion with a bounded timeout, stops and closes the generation task, then uses a new on-demand task to write the safe voltage.

If safe-state restoration fails, the result is `OUTPUT_SAFE_STATE_FAILED`. Treat the terminal state as unknown, make the system safe outside this process, and do not retry automatically. Process termination, power loss, driver failure, or OS failure can prevent user-space cleanup; independent hardware interlocks remain necessary for hazardous loads.

Counter output, relays, programmable power-up state changes, continuous generation, retriggering, arbitrary sample arrays, and arbitrary DAQmx property writes are not implemented.
