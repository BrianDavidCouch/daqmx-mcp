import json
from pathlib import Path

from daqmx_mcp import __version__

ROOT = Path(__file__).parents[2]
PLUGIN = ROOT / "codex-plugin" / "daqmx-mcp"


def test_plugin_manifest_and_mcp_configuration_are_portable() -> None:
    manifest = json.loads((PLUGIN / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "daqmx-mcp"
    assert manifest["version"] == __version__
    assert "Not affiliated" in manifest["interface"]["longDescription"]
    assert {"Read", "Write", "Local MCP"} <= set(manifest["interface"]["capabilities"])

    mcp = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["daqmx-mcp"]
    assert mcp["command"] == "daqmx-mcp"
    assert mcp["args"] == []
    assert mcp["env"] == {"DAQMX_MCP_BACKEND": "mock"}


def test_plugin_bundles_the_expected_skills_with_matching_names() -> None:
    expected = {
        "configure-analog-acquisition",
        "diagnose-daqmx-errors",
        "discover-hardware",
        "record-and-summarize",
        "review-acquisition",
        "safely-drive-outputs",
        "use-mock-backend",
    }
    skill_files = {path.parent.name: path for path in (PLUGIN / "skills").glob("*/SKILL.md")}
    assert set(skill_files) == expected
    for directory_name, skill_file in skill_files.items():
        lines = skill_file.read_text(encoding="utf-8").splitlines()
        assert lines[0] == "---"
        assert f"name: {directory_name}" in lines[1:4]
        assert any(line.startswith("description: ") for line in lines[1:4])
