# Changelog

All notable changes follow semantic versioning and will be recorded here.

## [0.2.0] - Unreleased

- Add separately gated static analog output, finite sine/square/triangle analog generation, and static digital output.
- Disable output by default; require exact output allowlists, strict types, per-call confirmation, conservative limits, and configured safe states.
- Explicitly disable analog regeneration and promote safe-state restoration failures to critical structured errors.
- Extend mock, cleanup, malicious-input, MCP, plugin, and NI simulated PCIe-6363 tests for output behavior.
- Add output safety documentation and a dedicated Codex output-review skill.

## [0.1.0] - 2026-07-18

- Initial finite input MCP server with deterministic mock and local `nidaqmx` backends.
- Exact allowlists, bounded acquisition, structured errors, audit logging, task cleanup, and confined TDMS/CSV recording.
- Codex plugin with local STDIO configuration and six input-oriented safety skills.
- Cross-platform CI, opt-in NI hardware/simulated-device tests, community files, and build-only release workflow.

The source repository was published publicly. No PyPI package or GitHub release was published.
