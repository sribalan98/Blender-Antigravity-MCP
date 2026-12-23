# Blender MCP Manager (Rust)

Standalone native **Rust (`eframe`/`egui`)** desktop manager and universal MCP bridge for **Blender 3.x–5.x** — **20 tools** + **7 compatibility aliases** over TCP `localhost:9876`, with **Standard MCP**, **Code Mode (Rhai)**, and **Hybrid** modes.

## Features

- **Single Zero-Dependency Executable (`BlenderMCPManager.exe`)**: Native dark `eframe`/`egui` GUI (~11.3 MB), no Python required for the manager or MCP server.
- **Embedded Blender Addon**: `blender_addon.py` and startup auto-hook are compiled directly into the binary and auto-installed into `%APPDATA%\Blender Foundation\Blender\<version>\scripts\`.
- **Triple Protocol Mode**:
  - **Hybrid (`--hybrid`, default)**: All 20 direct tools + Rhai Code Mode meta-tools.
  - **Code Mode (`--code-mode`)**: Compact `search_tools`, `get_tool_schema`, and `execute` (Rhai sandbox).
  - **Standard MCP (`--server`)**: Classic stdio JSON-RPC 2.0 server.
- **Universal AI Client Support** (one-click Activate / Remove, auto `.bak` backup):
  - Google Antigravity / Antigravity IDE (`~/.gemini/config/mcp_config.json`)
  - Claude Code (`~/.claude.json`) & Claude Desktop (`%APPDATA%\Claude\claude_desktop_config.json`)
  - OpenAI Codex CLI (`~/.codex/config.toml`)
  - Cursor (`~/.cursor/mcp.json`), Windsurf (`~/.codeium/windsurf/mcp_config.json`)
  - VS Code Copilot (`%APPDATA%\Code\User\mcp.json`), Cline (VS Code globalStorage)
  - One-click **Copy JSON** / **Copy TOML** snippets for any other client.

## Quick Start

1. Download **`BlenderMCPManager.exe`** from [Releases](https://github.com/sribalan98/Blender-Antigravity-MCP/releases).
2. Launch `BlenderMCPManager.exe`, pick your mode, and activate your AI client(s).
3. Click **Launch Blender** — the status pill turns green (`● BLENDER ONLINE (9876)`).

## CLI Flags

```text
BlenderMCPManager.exe --hybrid       # Hybrid MCP + Rhai Code Mode (stdio)
BlenderMCPManager.exe --code-mode    # Rhai Code Mode only (stdio)
BlenderMCPManager.exe --server       # Standard MCP server (stdio)
BlenderMCPManager.exe --activate     # Install addon + register detected AI clients
BlenderMCPManager.exe --deactivate   # Remove from all AI clients
```

## Source Code

Self-contained Cargo workspace inside this repo (`crates/mcp-blender` + `mcp-core`, `mcp-clients`, `mcp-ui` from [`sribalan98/mcp-lib`](https://github.com/sribalan98/mcp-lib)). Build locally with `cargo build --release`.
`blender_addon.py` is kept in this repo as reference/source for the embedded addon payload.
