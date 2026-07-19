# v0.2.0 output implementation plan

1. Pin decisions to current official MCP, Codex, NI-DAQmx Python, TDMS, gRPC, and trademark documentation.
2. Keep the MCP layer independent of a typed backend protocol; ship deterministic mock and lazy local implementations.
3. Centralize configuration, exact allowlists, validation, response bounding, path confinement, error translation, and audit logging.
4. Preserve the finite transaction-style input tools and add only bounded, explicitly confirmed analog and digital output transactions.
5. Disable output by default, require a separate exact output-channel allowlist, validate every command, and restore configured safe values before task cleanup.
6. Keep continuous/regenerative generation, arbitrary waveforms, counter output, relays, output triggers, and unrestricted task/property access out of scope.
7. Package seven conservative Codex skills with local STDIO configuration, mock-first examples, and an output-review workflow.
8. Verify formatting, types, packaging, mock behavior, cleanup and safe-state failure paths, malicious inputs, real MCP STDIO calls, and automatic hardware-test skipping.

The source repository already exists publicly with the user's approval. This plan does not authorize pushing the v0.2.0 changes or publishing a package or release.
