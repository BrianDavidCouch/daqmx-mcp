# Safety model and threat model

This software reduces accidental misuse; it cannot determine whether wiring, grounding, isolation, voltage, current, environment, or connected equipment is safe. A qualified person must review the physical setup and every proposed acquisition.

## Enforced invariants

- Input operations only; no analog/digital/counter output, relay, reset, calibration change, or arbitrary DAQmx property write.
- Exact, explicit device and full physical-channel names. Discovery results are filtered by the same allowlists.
- Exactly one finite bound: `sample_count` or `duration_seconds`.
- Server-side maxima for rate, samples per channel, duration, channels, and returned preview.
- Finite numbers, ordered voltage limits, known terminal-mode enum, and device-local `/Device/PFI#` trigger syntax.
- Recording accepts only a basename, approved format, approved root, and a path that does not already exist.
- Task stop and close run after success, timeout, cancellation reaching the worker, or exception.
- Audit events omit acquired samples and secrets.

The server rejects an unsafe request. It never silently substitutes another device, channel, voltage range, rate, terminal mode, trigger, or file.

## Trust boundaries

The AI client and prompt are untrusted request sources. Configuration is operator-controlled policy. The local OS account, installed driver, NI MAX configuration, hardware, wiring, and recording/audit directories remain trusted operational dependencies. STDIO intentionally avoids a network listener; do not expose it through a remote transport without authentication and a new review.

## Known limitations

- Client cancellation cannot guarantee immediate interruption of a blocking vendor-driver call; the finite read timeout bounds normal calls and cleanup follows when control returns.
- A DAQmx self-test checks device resources, not connected circuitry.
- The server does not verify hardware-specific rate aggregation, settling, input impedance, common-mode range, or trigger-route support before the driver call. DAQmx remains the final capability validator.
- Host timestamps are not synchronized hardware timestamps.
