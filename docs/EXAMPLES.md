# Examples and acquisition limitations

Example prompts are in `examples/prompts.md` and the plugin. Start with discovery, then details/channels, then review the proposed configuration, then acquire.

Example bounded request: acquire `MockDev1/ai0` at 1,000 Hz for 1,000 samples with `DIFFERENTIAL`, a -5 V to +5 V input range, and no trigger. A duration request is converted upward with `ceil(rate × duration)` and returned with the effective duration.

For larger bounded captures, use `record_analog_voltage` with a simple unused basename and `tdms` (preferred for NI-oriented workflows) or `csv`. MCP returns only statistics and the configured preview, never the full large array.

Timing, buffering, rate aggregation, per-channel settling, synchronization, trigger routing, and supported terminal modes vary by device and driver. MCP transport is appropriate for control and summaries, not sample streaming. Version 0.1.0 reads a complete bounded acquisition in process before portable TDMS/CSV writing; it does not provide continuous streaming or hardware-clock synchronization across devices.
