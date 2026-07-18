# Troubleshooting

Call `get_server_status` first. If `local` is unavailable, verify the NI-DAQmx system driver separately from the
Python binding: `python -m pip show nidaqmx` proves only that the binding is installed, while
`nidaqmx.system.System.local().driver_version` must also load the system runtime. On Linux, `nilsdev --verbose` is
an additional NI-provided discovery diagnostic. Mock mode never requires the NI driver.

Common codes handled by `explain_daqmx_error` include invalid device (`-200220`), invalid/cleared task (`-200088`), read/trigger timeout (`-200284`), and reserved resource (`-50103`). Always retain the complete original message and numeric code.

- Device/channel not allowed: correct the operator-owned exact allowlist; do not relax validation in a prompt.
- Trigger timeout: confirm `/Device/PFI#`, edge, route support, wiring, and signal arrival.
- Resource reserved: close NI MAX test panels and other DAQ applications; transactions clear tasks when control returns.
- Recording rejected: use an unused basename with the selected extension inside the configured root.
- Terminal mode rejected by driver: query channel details and consult the specific device documentation; do not substitute a different mode silently.
