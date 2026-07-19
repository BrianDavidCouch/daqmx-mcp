# Compatibility and verification matrix

No hardware compatibility is claimed without testing.

| Area | v0.2.0 status |
|---|---|
| Linux, Python 3.10 | Mock and local simulated-device tests passed on Ubuntu 22.04.5, kernel 6.8.0-1059-azure, Python 3.10.12 |
| Windows, Python 3.10-3.13 | Mock CI configured; local hardware path is the primary target but was not verified in this environment |
| macOS, Python 3.10-3.13 | Mock CI configured; NI-DAQmx local backend not claimed |
| MCP Python SDK | 1.28.1 tested over real STDIO initialization using protocol revision 2025-11-25; dependency capped below 2 |
| `nidaqmx` | 1.5.0 tested against the installed local driver; dependency remains optional |
| NI-DAQmx driver | 26.3.1 tested on Ubuntu 22.04.5 with the NI 2026 Q2 Linux repository |
| NI Hardware Configuration Utility | 26.3.0 used to create the simulated device |
| NI simulated device | Simulated PCIe-6363 named `SimDev1`, self-test passed |
| Physical NI device | Unverified |
| Analog voltage, finite | Mock plus local simulated one- and two-channel reads, differential configuration, statistics, and bounded previews verified |
| Software-timed digital input | Mock plus local simulated single-line read verified |
| Static analog output | Mock plus local simulated PCIe-6363 bounded hold and 0 V safe-state restoration verified; physical voltage unverified |
| Finite analog waveform output | Mock plus local simulated PCIe-6363 finite generation, regeneration disabled, and 0 V safe-state restoration verified; physical waveform unverified |
| Static digital output | Mock plus local simulated PCIe-6363 bounded hold and low safe-state restoration verified; physical logic level unverified |
| Digital start trigger | Validation and simulated local transaction verified; external edge behavior and physical routing unverified |
| TDMS/CSV | Writers covered by automated tests and both formats recorded from the simulated local backend |
| MCP tools | All twelve v0.2.0 tools covered through FastMCP; final spawned-STDIO verification recorded below |
| PXI/cDAQ/CompactRIO | No compatibility claim; roadmap testing item |

CI covers Python 3.10 through 3.13 on Windows, Ubuntu, and macOS for the mock layer. Hardware jobs are intentionally not part of public CI.

## Verification performed on 2026-07-18

- 51 automated tests passed, including five explicitly enabled local NI integration tests and a spawned-process MCP STDIO integration test; total measured source coverage was 89%.
- Ruff lint and formatting checks, strict mypy, plugin validation, and validation of all seven bundled skills passed.
- The 0.2.0 sdist and wheel built successfully; the wheel contains the `py.typed` marker, Apache-2.0 license, notice, and expected console entry point.
- The wheel and its declared dependencies installed into a clean temporary environment; `daqmx-mcp --check-config` passed and the installed package reported version 0.2.0.
- `pip-audit` reported no known vulnerabilities in installed third-party packages. The unpublished local `daqmx-mcp` package itself was skipped because it does not exist on PyPI.
- NI's command-line self-test and project discovery identified `SimDev1` as a simulated PCIe-6363. Local tests covered exact AI/DI/AO/DO discovery, supported terminal/range reporting, finite AI, software-timed DI, bounded AO/DO, finite AO generation with regeneration disabled, optional input-trigger configuration, safe-state and task cleanup followed by a fresh acquisition, both recording formats, structured errors, audit minimization, and unsafe-input rejection.
- A real spawned MCP STDIO client session negotiated protocol revision 2025-11-25, reported server version 0.2.0, exercised all 12 tools against the mock backend, verified destructive annotations on the three output tools, and observed `safe_state_restored: true` for each output transaction. All 12 tools were also exercised against the NI simulated device through FastMCP's tool dispatch path.

NI simulation exercises driver discovery, task configuration, routing validation, reads/writes, recording, and cleanup paths. It does **not** verify electrical safety, signal accuracy, output voltage/current or logic levels at a load, safe-state behavior after process/power failure, hardware timing, external trigger edges, synchronization, sustained buffering, physical-device IOMMU behavior, or compatibility with any physical product. Simulated values must not be interpreted as measurements.
