---
name: record-and-summarize
description: Record a reviewed finite analog-voltage acquisition to bounded TDMS or CSV and summarize statistics without returning huge arrays.
---

Review the acquisition before execution. Prefer TDMS; use CSV when portability is requested. Supply only a new simple basename and accept the server-approved directory. After `record_analog_voltage`, report path, size, rate/count/duration, units, statistics, preview truncation, and warnings. Never request overwrite, path traversal, arbitrary paths, continuous recording, or raw large samples through MCP.
