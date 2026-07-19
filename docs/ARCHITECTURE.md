# Architecture

```text
MCP client -> FastMCP tool adapters -> DaqmxService -> SafetyPolicy
                                           |       -> AuditLogger
                                           |       -> Recording writer
                                           v
                                      DaqBackend protocol
                                      /                 \
                         deterministic mock       local nidaqmx
                                                       |
                                                  NI-DAQmx driver
```

The MCP functions only translate typed arguments. `DaqmxService` owns policy and response construction. Backends return normalized domain models and never decide allowlists or response sizes. Hardware imports are confined to `backends/local.py` and loaded lazily.

Each local acquisition constructs one unnamed DAQmx task, adds explicit input channels, configures finite timing and an optional digital edge trigger, reads with a bounded timeout, then stops and closes the task in `finally`. Static outputs use an on-demand task, a bounded hold, a safe-state write, and cleanup. Finite analog waveform output disables regeneration, waits for task completion, closes the generation task, and writes the safe voltage through a separate on-demand task. Cleanup failure becomes a critical structured error. There is no server-side task registry or continuous mode, so no cancellation tool is exposed.

The backend protocol is the extension point for a future NI gRPC Device Server implementation. That backend must add authenticated channel creation, explicit session ownership, remote cleanup tests, transport security, and a separate threat-model review. The current process exposes only local STDIO.

TDMS recording uses npTDMS after bounded acquisition. This is portable and testable without the NI driver, but is not the direct-to-disk NI-DAQmx logging path. Direct DAQmx TDMS streaming may be added after device testing without changing MCP schemas.
