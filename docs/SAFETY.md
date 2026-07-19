# Safety model and threat model

This software reduces accidental misuse; it cannot determine whether wiring, grounding, isolation, voltage, current, load, environment, or connected equipment is safe. A qualified person must review the physical setup and every proposed input or output operation.

## Enforced invariants

- Output is disabled by default and requires a separate exact allowlist plus explicit per-call confirmation.
- Analog output is static/bounded-hold or finite sine/square/triangle only. Digital output is static/bounded-hold only. No continuous generation or regeneration.
- Configured analog and digital safe states are written before output tasks are released. Failure is promoted to `OUTPUT_SAFE_STATE_FAILED` and the physical state is considered unknown.
- No counter output, relay, reset, programmable power-up change, calibration change, or arbitrary DAQmx property write.
- Exact, explicit device and full physical-channel names. Discovery results are filtered by the same allowlists.
- Exactly one finite bound: `sample_count` or `duration_seconds`.
- Server-side maxima for rate, samples per channel, duration, channels, and returned preview.
- Separate server-side maxima for output voltage, rate, samples, duration, hold time, channel count, and minimum waveform samples per cycle.
- Finite numbers, ordered voltage limits, known terminal-mode enum, and device-local `/Device/PFI#` trigger syntax.
- Recording accepts only a basename, approved format, approved root, and a path that does not already exist.
- Task stop and close run after success, timeout, cancellation reaching the worker, or exception. Output cleanup also attempts the configured safe state.
- Audit events omit acquired samples and secrets.

The server rejects an unsafe request. It never silently substitutes or coerces another device, channel, voltage/state, rate, duration, terminal mode, trigger, or file.

## Trust boundaries

The AI client and prompt are untrusted request sources. Configuration is operator-controlled policy. The local OS account, installed driver, NI MAX configuration, hardware, wiring, and recording/audit directories remain trusted operational dependencies. STDIO intentionally avoids a network listener; do not expose it through a remote transport without authentication and a new review.

## Known limitations

- Client cancellation cannot guarantee immediate interruption of a blocking vendor-driver call; finite timeouts bound normal calls and cleanup follows when control returns.
- Process termination, OS/driver failure, disconnection, or power loss can defeat user-space output cleanup. Hazardous systems require independent hardware interlocks and emergency isolation.
- A successful output call reports a commanded software transaction, not measured voltage/current at the load.
- A DAQmx self-test checks device resources, not connected circuitry.
- The server does not verify hardware-specific rate aggregation, settling, input impedance, common-mode range, or trigger-route support before the driver call. DAQmx remains the final capability validator.
- Host timestamps are not synchronized hardware timestamps.
