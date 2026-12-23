# Blender MCP — Standalone Antigravity ↔ Blender Bridge

Connect **Google Antigravity** to **Blender** via the Model Context Protocol (MCP) using a single, self-contained executable.

> [!TIP]
> **Zero External Dependencies**: All components (GUI Manager, MCP Server, and Blender Addon) are embedded inside `BlenderMCPManager.exe`. You do not need Python or external `.py` scripts on your computer or your friend's computer!

---

## Architecture

```
Google Antigravity / Gemini
          │
          │  JSON-RPC 2.0 (stdio)
          ▼
BlenderMCPManager.exe --server  (Integrated MCP Engine)
          │
          │  TCP socket localhost:9876
          ▼
blender_addon.py                (Auto-injected into Blender)
          │
          ▼
Blender 3D (All versions: 3.x, 4.x, 5.x)
```

---

## Quick Setup (1-Click)

1. **Run `BlenderMCPManager.exe`**:
   - Double-click `BlenderMCPManager.exe`.
2. **Click "▶ Activate MCP"**:
   - Automatically detects all installed Blender versions.
   - Automatically installs `blender_addon.py` into Blender's user scripts/addons directory.
   - Automatically installs `blender_mcp_startup.py` so Blender starts the MCP server automatically every time it opens.
   - Injects the server configuration into `~/.gemini/config/mcp_config.json`.
3. **Launch Blender**:
   - Click **"🚀 Launch Blender"** right from the manager (or open Blender normally).
   - The MCP socket probe will immediately turn green: `● Blender Socket: ONLINE (9876)`.
4. **Start Prompting Antigravity**:
   - Antigravity now has real-time full control of your Blender scene!

---

## Standalone Features

- **Self-Contained Executable**: Send just `BlenderMCPManager.exe` to anyone; it contains everything required.
- **Auto-Injection Engine**: Automatically detects Blender in `%APPDATA%\Blender Foundation\Blender\*` and `Program Files`.
- **Startup Auto-Run**: No need to manually open the sidebar and click "Start Server" in Blender; the startup hook starts it automatically on port 9876.
- **Headless MCP Mode (`--server`)**: Directly serves Antigravity over stdio JSON-RPC without opening any windows or consoles.
- **One-Shot CLI Flags**:
  - `BlenderMCPManager.exe --activate` : Injects addon and configures MCP headlessly.
  - `BlenderMCPManager.exe --deactivate` : Removes MCP registration.
  - `BlenderMCPManager.exe --server` : Runs MCP server stdio loop.

---

## Available Tools (15)

| Tool | Description |
|---|---|
| `blender_get_scene_info` | Scene dump: objects, positions, mesh stats, frames |
| `blender_get_object_info` | Detailed information about a single object |
| `blender_execute_python` | Run arbitrary `bpy` Python script |
| `blender_create_object` | Create primitives (CUBE, SPHERE, MONKEY, LIGHT, CAMERA, etc.) |
| `blender_delete_object` | Delete object by name |
| `blender_transform_object` | Move, rotate, or scale an object |
| `blender_set_material` | Assign Principled BSDF material with color/roughness/metallic |
| `blender_render` | Render the scene (Cycles/EEVEE) and optionally save image |
| `blender_save_file` | Save the current `.blend` file |
| `blender_list_collections` | Inspect scene collections and their members |
| `blender_set_keyframe` | Keyframe an object's location/rotation/scale on the timeline |
| `blender_select_object` | Select and set active object |
| `blender_join_objects` | Join multiple meshes into one |
| `blender_set_frame` | Set the active timeline frame |
| `blender_apply_modifier` | Add/apply modifiers (SUBSURF, MIRROR, BEVEL, BOOLEAN, etc.) |

---

## Files

```
f:\blender mcp\
├── BlenderMCPManager.exe   ← All-in-one standalone executable (Share this file!)
├── blender_mcp_manager.py ← Manager & integrated server source code
├── blender_addon.py       ← Blender addon source code
├── mcp_server.py          ← Standalone MCP server script (optional reference)
├── BlenderMCPManager.spec ← PyInstaller build specification
└── README.md              ← Documentation
```
