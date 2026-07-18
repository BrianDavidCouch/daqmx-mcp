# Compatibility and verification matrix

No hardware compatibility is claimed without testing.

| Area | v0.1.0 status |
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
| Digital start trigger | Validation and simulated local transaction verified; external edge behavior and physical routing unverified |
| TDMS/CSV | Writers covered by automated tests and both formats recorded from the simulated local backend |
| MCP tools | All nine v0.1.0 tools invoked successfully through a spawned STDIO server using the official client SDK |
| PXI/cDAQ/CompactRIO | No compatibility claim; roadmap testing item |

CI covers Python 3.10 through 3.13 on Windows, Ubuntu, and macOS for the mock layer. Hardware jobs are intentionally not part of public CI.

## Verification performed on 2026-07-18

- 28 automated tests passed, including five explicitly enabled local NI integration tests; total measured source coverage was 88%.
- Ruff lint and formatting checks, strict mypy, plugin validation, and validation of all six bundled skills passed.
- The 0.1.0 sdist and wheel built successfully; the wheel contains the `py.typed` marker, Apache-2.0 license, notice, and expected console entry point.
- `pip-audit` reported no known vulnerabilities in installed third-party packages. The unpublished local `daqmx-mcp` package itself was skipped because it does not exist on PyPI.
- NI's command-line self-test and project discovery identified `SimDev1` as a simulated PCIe-6363. Local tests covered exact channel discovery, supported terminal/range reporting, finite AI, DI, optional trigger configuration, cleanup followed by a fresh acquisition, both recording formats, structured errors, audit minimization, and unsafe-input rejection.
- A real MCP STDIO client session negotiated protocol revision 2025-11-25, reported server version 0.1.0, and exercised every tool against the local backend.

NI simulation exercises driver discovery, task configuration, routing validation, reads, recording, and cleanup paths. It does **not** verify electrical safety, signal accuracy, hardware timing, external trigger edges, synchronization, sustained buffering, physical-device IOMMU behavior, or compatibility with any physical product. Simulated sample values must not be interpreted as measurements.
