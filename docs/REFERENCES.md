# Architecture and packaging references

Reviewed on 2026-07-18. These links are references, not copied project content.

- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk): stable v1.x FastMCP, structured output, STDIO, instructions, and tool annotations. v2 remained prerelease, so v0.2.0 pins `<2`.
- [MCP tool-annotation risk guidance](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/): destructive/read-only/idempotent/open-world hints are risk vocabulary, not enforcement.
- [Official Codex MCP documentation](https://developers.openai.com/codex/mcp/): local STDIO configuration and shared desktop/CLI/IDE configuration.
- [Official Codex plugin documentation](https://developers.openai.com/codex/plugins/): required manifest, `.mcp.json`, skills, and marketplace workflow.
- [NI-supported `nidaqmx-python` documentation](https://nidaqmx-python.readthedocs.io/en/stable/): finite task read/write behavior, system discovery, terminal modes, triggers, digital I/O, errors, and TDMS logging.
- [`nidaqmx` stream-writer documentation](https://nidaqmx-python.readthedocs.io/en/stable/stream_writers.html): output writer timing and completion semantics.
- [NI analog-output regeneration guidance](https://www.ni.com/en/support/documentation/supplemental/06/analog-output-regeneration-in-ni-daqmx.html): regeneration behavior and why continuous reuse is excluded.
- [NI analog-output generation methods](https://www.ni.com/docs/en-US/bundle/cdaq-9170-9173-9177/page/analog-output-data-generation-methods.html): on-demand, finite, continuous, and buffering distinctions.
- [NI Python resources](https://www.ni.com/en/support/documentation/supplemental/16/python-resources-for-ni-hardware-and-software.html): NI identifies `nidaqmx` as its supported Python API for NI-DAQmx hardware.
- [NI-DAQmx simulated-device guidance](https://www.ni.com/docs/en-US/bundle/ni-daqmx/page/simulated-devices.html): driver-level testing without physical hardware.
- [NI Linux simulated-device procedure](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA0VU00000011en0AA): Hardware Configuration Utility workflow for adding a supported simulated DAQ device.
- [NI Linux Device Drivers 2026 Q2 compatibility](https://www.ni.com/en/support/documentation/compatibility/26/ni-linux-device-drivers-2026-q2-compatibility.html): supported distributions, minimum kernels, and package names.
- [NI Ubuntu installation instructions](https://www.ni.com/docs/en-US/bundle/ni-platform-on-linux-desktop/page/installing-ni-products-ubuntu.html): signed repository and package-manager installation workflow.
- [NI-DAQmx Linux tools](https://www.ni.com/en/support/documentation/supplemental/18/daqmx-for-desktop-linux-tools.html): `nilsdev` and `nidaqmxconfig` diagnostics.
- [NI trademark and logo guidelines](https://www.ni.com/en/about-ni/legal/trademarks-and-logo-guidelines.html): no logos, referential use, and explicit non-affiliation language.
- [`nidaqmx` gRPC session options](https://nidaqmx-python.readthedocs.io/en/stable/grpc_session_options.html): future NI gRPC Device Server backend extension point and session-ownership semantics.
