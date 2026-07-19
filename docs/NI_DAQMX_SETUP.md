# NI-DAQmx and simulated-device testing

NI software is separate from this independent community project and subject to NI's licenses. This repository
contains no NI software, drivers, binaries, or documentation.

## Windows

Windows is the primary local-hardware platform. Install a compatible NI-DAQmx driver from National Instruments, then install this project's optional Python dependency:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[local,dev]"
```

In NI Measurement & Automation Explorer (NI MAX), confirm the driver and device first. To test without physical hardware, create an NI-DAQmx simulated device in NI MAX, choose a model whose input features you intend to exercise, run its NI MAX self-test, and copy its exact device and input channel names into a local configuration. Simulation validates API/task configuration paths but not real signals, timing fidelity, routing, wiring, or electrical behavior.

```powershell
daqmx-mcp --check-config --config .\local-config.json
daqmx-mcp --config .\local-config.json
```

## Linux desktop

NI documents DAQ-device simulation on supported Linux desktop releases through NI Hardware Configuration
Utility. Follow NI's current distribution-specific installation instructions, install the `ni-daqmx` and
`ni-hwcfg-utility` packages from an NI-signed repository, and restart if NI's installer requires it. In Hardware
Configuration Utility, use **Edit > Add hardware > Simulated**, choose a device model that NI lists as supported,
and assign an explicit resource name. Do not change kernel or IOMMU settings merely for simulation; evaluate NI's
kernel guidance separately before connecting physical PCI/PXI hardware.

Useful post-install diagnostics include:

```bash
nilsdev --verbose
python -c 'import nidaqmx; print(nidaqmx.system.System.local().driver_version)'
```

The initial v0.1.0 verification used NI-DAQmx 26.3.1 and Hardware Configuration Utility 26.3.0 on Ubuntu
22.04.5. A simulated PCIe-6363 named `SimDev1` passed NI self-test and the opt-in project suite. This
is a record of one tested software configuration, not a compatibility claim for physical PCIe-6363
hardware or other devices.

## Opt-in local integration suite

The local suite skips unless explicitly enabled. Once a simulated or reviewed physical device exists, supply its
exact AI, DI, AO, and DO names and explicit input voltage bounds. When enabled, a missing driver or missing variable is a test
failure, not a skip.

```bash
export DAQMX_MCP_RUN_HARDWARE_TESTS=1
export DAQMX_MCP_TEST_REQUIRE_SIMULATED=1
export DAQMX_MCP_TEST_DEVICE=Dev1
export DAQMX_MCP_TEST_AI_CHANNEL=Dev1/ai0
export DAQMX_MCP_TEST_DI_LINE=Dev1/port0/line0
export DAQMX_MCP_TEST_AO_CHANNEL=Dev1/ao0
export DAQMX_MCP_TEST_DO_LINE=Dev1/port0/line2
export DAQMX_MCP_TEST_MIN_VOLTAGE=-10
export DAQMX_MCP_TEST_MAX_VOLTAGE=10
# Optional bounded trigger/timeout cleanup test, if the selected model exposes PFI0:
export DAQMX_MCP_TEST_TRIGGER_SOURCE=/Dev1/PFI0
pytest -m hardware -q
```

The suite verifies driver discovery, the simulated flag, device/channel details, self-test, finite analog input,
software-timed digital input, bounded analog/digital output with safe-state cleanup, all twelve MCP tools, bounded previews and statistics, CSV and TDMS files, audit data
minimization, unsafe request rejection, and a fresh acquisition after the optional triggered transaction. Replace
the example resource names with values reported by NI tooling; never assume `Dev1` or these channel names exist.
