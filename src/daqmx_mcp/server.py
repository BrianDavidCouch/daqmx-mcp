from __future__ import annotations

import argparse
import sys

from mcp.server.fastmcp import FastMCP

from daqmx_mcp import __version__
from daqmx_mcp.backends import LocalDaqmxBackend, MockDaqBackend
from daqmx_mcp.config import ConfigError, ServerConfig, load_config
from daqmx_mcp.service import DaqmxService
from daqmx_mcp.tools import register_tools

INSTRUCTIONS = """INDEPENDENT COMMUNITY PROJECT: not affiliated with, endorsed by, or supported by National
Instruments. Always use explicit allowed device/channel names; never invent names or bypass limits. Review terminal
mode, voltage range, sample rate, duration, trigger, load, grounding, safe state, and wiring with a qualified person.
Outputs are disabled by default and require a separate allowlist plus explicit per-call confirmation. Output tools
drive physical terminals, are potentially destructive, and must never be called merely to test availability. Tool
results and self-tests are not proof that a command reached a load or that a connected system is electrically safe.
Never claim electrical safety or untested compatibility. No relay, reset, calibration change, arbitrary property
write, continuous input/output, output regeneration, shell, or code execution is available."""


def create_server(config: ServerConfig | None = None) -> FastMCP:
    config = config or load_config()
    backend = MockDaqBackend() if config.backend == "mock" else LocalDaqmxBackend()
    service = DaqmxService(config, backend)
    mcp = FastMCP(name="daqmx-mcp", instructions=INSTRUCTIONS, json_response=True)
    # FastMCP 1.28 does not expose the low-level Server `version` argument. Set it so MCP initialization reports
    # this project's release rather than falling back to the SDK package version.
    mcp._mcp_server.version = __version__  # noqa: SLF001
    register_tools(mcp, service)
    return mcp


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Safety-bounded community MCP server for NI-DAQmx input and output")
    parser.add_argument("--config", help="Path to a JSON configuration file (or use DAQMX_MCP_CONFIG)")
    parser.add_argument("--check-config", action="store_true", help="Validate configuration and exit")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"daqmx-mcp configuration error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    if args.check_config:
        print("daqmx-mcp configuration is valid")
        return
    create_server(config).run(transport="stdio")
