# Risk register

| Risk | Severity | v0.2.0 treatment | Remaining risk |
|---|---:|---|---|
| Incorrect wiring, voltage range, grounding, or terminal mode | Critical | Explicit inputs, conservative limits, repeated qualified-review warnings | Software cannot establish electrical safety |
| Model invents a device/channel or bypasses policy | High | Exact fail-closed allowlists and strict name validation | Operator can configure an unsafe allowlist |
| Runaway acquisition or MCP payload | High | Finite-only XOR bound, rate/count/duration/channel caps, bounded preview | Driver or hardware can still stall until the bounded read timeout |
| Leaked DAQmx task reserves hardware | High | One task per call; stop and close in `finally`; cleanup tests | Process termination or driver failure can defeat user-space cleanup |
| Output damages a load or creates a hazardous state | Critical | Disabled by default; separate allowlist; explicit confirmation; voltage/rate/sample/duration/hold/channel limits | Configuration and software cannot establish wiring, load, current, grounding, or environmental safety |
| Output remains energized after failure | Critical | Safe state written in cleanup; regeneration disabled; cleanup failure promoted to critical structured error | Process termination, power loss, driver/OS failure, or independent hardware faults can defeat cleanup; hardware interlocks remain necessary |
| Model drives output merely to test it | High | Destructive tool annotations, server instructions, plugin review workflow, per-call confirmation | A user/client can still explicitly authorize a harmful reviewed-looking request |
| Recording escapes or overwrites files | High | Basename-only, resolved approved root, format allowlist, exclusive/no-overwrite behavior | Approved directory permissions remain an operator responsibility |
| Plugin prompts weaken server policy | High | Skills must review and never bypass server limits | A different client can ignore instructional guidance, but not server enforcement |
| Trademark/name implies affiliation | Medium | Prominent non-affiliation and trademark notice; no NI logos | `daqmx-mcp` is a working name pending pre-publication legal/name review |
| Untested device/driver behavior | Medium | NI-DAQmx 26.3.1 and a simulated PCIe-6363 were exercised through the opt-in integration suite and real MCP STDIO transport | Physical hardware, signals, timing, routing, and electrical behavior remain unverified |
| Acquired data leaks through logs | Medium | Audit log records metadata, not samples | Device/channel names and file paths may still be sensitive operational metadata |
| Future remote backend expands attack surface | High | Backend protocol only; no network listener/auth in v0.2.0 | gRPC backend requires a new threat model, authorization, and output-specific interlocks |
