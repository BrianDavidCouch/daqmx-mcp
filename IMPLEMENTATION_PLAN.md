# v0.1.0 implementation plan

1. Pin decisions to current official MCP, Codex, NI-DAQmx Python, TDMS, gRPC, and trademark documentation.
2. Keep the MCP layer independent of a typed backend protocol; ship deterministic mock and lazy local implementations.
3. Centralize configuration, exact allowlists, validation, response bounding, path confinement, error translation, and audit logging.
4. Expose only finite transaction-style input tools. A transaction owns its task and stops/closes it in `finally`.
5. Package six conservative Codex skills with local STDIO configuration and mock-first examples.
6. Verify formatting, types, packaging, mock behavior, cleanup, malicious inputs, and automatic hardware-test skipping.

No publish, push, public repository creation, or package release is part of this plan.
