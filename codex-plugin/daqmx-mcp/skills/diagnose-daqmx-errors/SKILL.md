---
name: diagnose-daqmx-errors
description: Diagnose a complete NI-DAQmx error code and message using read-only status/discovery and conservative checks.
---

Preserve the exact numeric code and full original message. Call `explain_daqmx_error`, then use only read-only status/discovery if needed. Separate dependency/driver, device, channel, timing/trigger, reservation, and wiring possibilities. Do not reset, calibrate, write properties, execute code, or claim the fix establishes electrical safety.
