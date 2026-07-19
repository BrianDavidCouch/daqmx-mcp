# Codex MCP and plugin setup

The independent community plugin is at `codex-plugin/daqmx-mcp`. It contains local STDIO MCP configuration, seven workflow skills, and prompt examples. Its default MCP command starts installed `daqmx-mcp` in mock mode with output disabled.

For direct MCP setup after installing the Python package:

```bash
codex mcp add daqmx-mcp --env DAQMX_MCP_CONFIG=/absolute/path/to/your-config.json -- daqmx-mcp
codex mcp list
```

Do not enable physical outputs in the plugin's bundled configuration. Point `DAQMX_MCP_CONFIG` to a separately reviewed operator-controlled file with `output_enabled`, exact output allowlists, limits, and safe states. The output skill requires review and confirmation but cannot replace server policy or hardware interlocks.

In the ChatGPT desktop app, open **Settings → MCP servers → Add server**, choose STDIO, enter the installed `daqmx-mcp` command and environment, save, and restart. In the IDE extension, use its gear menu, **MCP servers → Add server**, then restart the extension. These local Codex surfaces share MCP configuration. ChatGPT web does not read local Codex configuration.

For an isolated local plugin test, assemble a marketplace root (these paths are relative, not developer-specific):

```bash
mkdir -p local-marketplace/plugins local-marketplace/.agents/plugins
cp -R codex-plugin/daqmx-mcp local-marketplace/plugins/daqmx-mcp
cp codex-plugin/marketplace.example.json local-marketplace/.agents/plugins/marketplace.json
codex plugin marketplace add ./local-marketplace
codex plugin add daqmx-mcp@daqmx-mcp-local
```

In the ChatGPT desktop app, restart, open the Plugins Directory, select **daqmx-mcp Local Development**, install the plugin, and start a new chat. Codex CLI can use the `codex plugin add` command above. On the same Codex host, restart the IDE extension so it reloads the shared plugin skills and MCP configuration; if that extension version has no plugin-management UI, install through the CLI first.

Remove or update the temporary marketplace through `codex plugin marketplace` commands, not by hand-editing Codex configuration. Do not publish or submit this working-name plugin until the name/trademark and legal metadata have been reviewed.
