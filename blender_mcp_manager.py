"""
Blender MCP Bridge Manager (All-In-One Standalone)
=================================================
Engineered for Google Antigravity & Blender 3D MCP Protocol.
Author: SRIYO GOD

Integrates:
  1. GUI / CLI Bridge Manager
  2. Integrated MCP JSON-RPC Server (--server mode)
  3. Automatic Blender Add-on & Startup Hook Injector
  4. Embedded Zero-Dependency In-Memory Payloads
"""

import sys
import os
import io
import re
import json
import socket
import atexit
import signal
import shutil
import zlib
import base64
import threading
import traceback
import subprocess
from datetime import datetime
from pathlib import Path

# Optional GUI imports (fallback gracefully to CLI if Tkinter unavailable)
try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    HAS_TKINTER = True
except ImportError:
    HAS_TKINTER = False


# ─────────────────────────────────────────────────────────────
# Embedded In-Memory Payloads (Compressed Base64)
# ─────────────────────────────────────────────────────────────

# In-memory compressed blender_addon.py
_EMBEDDED_ADDON_PAYLOAD = (
    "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"
)

# In-memory compressed mcp_server.py
_EMBEDDED_SERVER_PAYLOAD = (
    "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"
)


# ─────────────────────────────────────────────────────────────
# Integrated MCP Server Implementation (JSON-RPC 2.0 stdio)
# ─────────────────────────────────────────────────────────────

BLENDER_HOST = "localhost"
BLENDER_PORT = 9876
SOCKET_TIMEOUT = 30


class BlenderSocketClient:
    """Persistent TCP connection to the Blender addon socket server."""
    def __init__(self, host: str = BLENDER_HOST, port: int = BLENDER_PORT):
        self.host = host
        self.port = port
        self._sock = None
        self._lock = threading.Lock()

    def _connect(self):
        if self._sock is not None:
            return
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.settimeout(SOCKET_TIMEOUT)
        self._sock.connect((self.host, self.port))

    def send_command(self, command: str, params: dict) -> dict:
        with self._lock:
            try:
                self._connect()
                payload = json.dumps({"command": command, "params": params}) + "\n"
                self._sock.sendall(payload.encode("utf-8"))
                response_bytes = b""
                while b"\n" not in response_bytes:
                    chunk = self._sock.recv(65536)
                    if not chunk:
                        raise ConnectionError("Blender closed the connection")
                    response_bytes += chunk
                return json.loads(response_bytes.split(b"\n")[0].decode("utf-8"))
            except Exception:
                if self._sock:
                    try:
                        self._sock.close()
                    except Exception:
                        pass
                self._sock = None
                raise


MCP_TOOLS = [
    {
        "name": "blender_get_scene_info",
        "description": "Return a full summary of the current Blender scene: all objects with their type, location, rotation, scale, and mesh stats.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "blender_get_object_info",
        "description": "Return detailed info about a specific object in Blender.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Exact Blender object name"}},
            "required": ["name"],
        },
    },
    {
        "name": "blender_execute_python",
        "description": "Execute arbitrary Python code inside Blender using the bpy module. Set a variable called 'result' to return data. Use this for advanced operations not covered by other tools.",
        "inputSchema": {
            "type": "object",
            "properties": {"code": {"type": "string", "description": "Python code to run inside Blender"}},
            "required": ["code"],
        },
    },
    {
        "name": "blender_create_object",
        "description": "Create a new 3D primitive object in Blender.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Object type: CUBE, SPHERE, CYLINDER, CONE, TORUS, PLANE, CIRCLE, MONKEY, LIGHT, CAMERA, EMPTY",
                },
                "name": {"type": "string", "description": "Optional name for the object"},
                "location": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "[x, y, z] coordinates (default [0,0,0])",
                },
            },
            "required": ["type"],
        },
    },
    {
        "name": "blender_delete_object",
        "description": "Delete an object from the scene by its name.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Exact name of the object to delete"}},
            "required": ["name"],
        },
    },
    {
        "name": "blender_transform_object",
        "description": "Move, rotate, or scale an existing object.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Exact object name"},
                "location": {"type": "array", "items": {"type": "number"}, "description": "[x, y, z] world location"},
                "rotation": {"type": "array", "items": {"type": "number"}, "description": "[rx, ry, rz] Euler angles in radians"},
                "scale": {"type": "array", "items": {"type": "number"}, "description": "[sx, sy, sz] scale factors"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "blender_set_material",
        "description": "Create and assign a Principled BSDF material with a base color, roughness, and metallic properties.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "object_name": {"type": "string", "description": "Target object name"},
                "material_name": {"type": "string", "description": "Name for the material"},
                "color": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "[R, G, B, A] color values from 0.0 to 1.0 (default [0.8, 0.8, 0.8, 1.0])",
                },
                "roughness": {"type": "number", "description": "Roughness from 0.0 (mirror) to 1.0 (diffuse, default 0.5)"},
                "metallic": {"type": "number", "description": "Metallic from 0.0 (dielectric) to 1.0 (metal, default 0.0)"},
            },
            "required": ["object_name", "material_name"],
        },
    },
    {
        "name": "blender_render",
        "description": "Trigger a render of the current scene and optionally save it to disk.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "output_path": {"type": "string", "description": "Absolute file path to save render (e.g. 'C:/render.png')"},
                "resolution_x": {"type": "integer", "description": "Render width in pixels (default: current scene setting)"},
                "resolution_y": {"type": "integer", "description": "Render height in pixels (default: current scene setting)"},
                "render_engine": {"type": "string", "description": "'CYCLES', 'BLENDER_EEVEE_NEXT', or 'BLENDER_EEVEE'"},
            },
            "required": [],
        },
    },
    {
        "name": "blender_save_file",
        "description": "Save the current Blender session to a .blend file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Absolute path to the .blend file to write"},
            },
            "required": ["filepath"],
        },
    },
    {
        "name": "blender_list_collections",
        "description": "List all collections in the current Blender file and the objects inside each.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "blender_set_keyframe",
        "description": "Insert a keyframe on an object's property at a specific timeline frame.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "object_name": {"type": "string", "description": "Target object name"},
                "data_path": {"type": "string", "description": "Property path: 'location', 'rotation_euler', 'scale'"},
                "frame": {"type": "integer", "description": "Timeline frame number to key"},
                "index": {"type": "integer", "description": "Axis index: 0 for X, 1 for Y, 2 for Z, or -1 for all axes (default: -1)"},
            },
            "required": ["object_name", "data_path", "frame"],
        },
    },
    {
        "name": "blender_select_object",
        "description": "Select an object and set it as the active object in Blender.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Exact name of the object to select"},
                "deselect_others": {"type": "boolean", "description": "If true, clears other selections first (default: true)"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "blender_join_objects",
        "description": "Join multiple mesh objects together into a single active mesh.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "active_name": {"type": "string", "description": "Name of the object that survives and receives the geometry"},
                "join_names": {"type": "array", "items": {"type": "string"}, "description": "List of object names to join into active"},
            },
            "required": ["active_name", "join_names"],
        },
    },
    {
        "name": "blender_set_frame",
        "description": "Set the current timeline frame in the Blender scene.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "frame": {"type": "integer", "description": "Target frame number"},
            },
            "required": ["frame"],
        },
    },
    {
        "name": "blender_apply_modifier",
        "description": "Add and configure a modifier on an object (e.g. SUBSURF, MIRROR, BOOLEAN, BEVEL, ARRAY).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "object_name": {"type": "string", "description": "Target object name"},
                "modifier_type": {
                    "type": "string",
                    "description": "Modifier type: SUBSURF, MIRROR, BOOLEAN, BEVEL, SOLIDIFY, ARRAY, DECIMATE, REMESH, SMOOTH, etc.",
                },
                "modifier_name": {"type": "string", "description": "Optional custom name for the modifier"},
                "apply": {"type": "boolean", "description": "If true, immediately bake/apply the modifier to mesh geometry (default: false)"},
                "properties": {"type": "object", "description": "Key/value pairs to set on the modifier (e.g. {'levels': 2})"},
            },
            "required": ["object_name", "modifier_type"],
        },
    },
]

TOOL_TO_COMMAND = {
    "blender_get_scene_info": "scene_info",
    "blender_get_object_info": "get_object_info",
    "blender_execute_python": "execute_python",
    "blender_create_object": "create_object",
    "blender_delete_object": "delete_object",
    "blender_transform_object": "transform_object",
    "blender_set_material": "set_material",
    "blender_render": "render",
    "blender_save_file": "save_file",
    "blender_list_collections": "list_collections",
    "blender_set_keyframe": "set_keyframe",
    "blender_select_object": "select_object",
    "blender_join_objects": "join_objects",
    "blender_set_frame": "set_frame",
    "blender_apply_modifier": "apply_modifier",
}


def run_mcp_server():
    """Runs the full standalone MCP JSON-RPC 2.0 server over stdio."""
    # Ensure Windows stdio streams are available in no-console mode
    if sys.stdin is None:
        try:
            sys.stdin = io.TextIOWrapper(open(0, "rb"), encoding="utf-8", errors="replace")
        except Exception:
            pass
    if sys.stdout is None:
        try:
            sys.stdout = io.TextIOWrapper(open(1, "wb"), encoding="utf-8", errors="replace")
        except Exception:
            pass
    if sys.stderr is None:
        try:
            sys.stderr = io.TextIOWrapper(open(2, "wb"), encoding="utf-8", errors="replace")
        except Exception:
            pass

    client = BlenderSocketClient()

    def send_resp(resp: dict):
        line = json.dumps(resp) + "\n"
        sys.stdout.write(line)
        sys.stdout.flush()

    def make_error(code: int, message: str, req_id=None):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    def handle_request(req: dict) -> dict | None:
        method = req.get("method", "")
        req_id = req.get("id", None)
        params = req.get("params", {})

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "blender-mcp-server", "version": "2.0.0"},
                },
            }

        if method == "notifications/initialized":
            return None

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

        if method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments", {})
            command = TOOL_TO_COMMAND.get(tool_name)
            if command is None:
                return make_error(-32601, f"Unknown tool '{tool_name}'", req_id)

            try:
                blender_resp = client.send_command(command, tool_args)
            except ConnectionRefusedError:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{
                            "type": "text",
                            "text": (
                                "ERROR: Cannot connect to Blender on localhost:9876.\n"
                                "Make sure Blender is running and the MCP Server is active."
                            )
                        }],
                        "isError": True,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"ERROR: {traceback.format_exc()}"}],
                        "isError": True,
                    },
                }

            if "error" in blender_resp:
                text = f"Blender error:\n{blender_resp['error']}"
                is_error = True
            else:
                text = json.dumps(blender_resp.get("result", blender_resp), indent=2)
                is_error = False

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "isError": is_error,
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if req_id is not None:
            return make_error(-32601, f"Method not found: {method}", req_id)
        return None

    # Main stdio loop
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as e:
                send_resp(make_error(-32700, f"Parse error: {e}"))
                continue
            try:
                resp = handle_request(req)
                if resp is not None:
                    send_resp(resp)
            except Exception:
                send_resp(make_error(-32603, traceback.format_exc(), req.get("id")))
    except (KeyboardInterrupt, BrokenPipeError):
        pass


# ─────────────────────────────────────────────────────────────
# Blender MCP Core Bridge & Auto-Injection Engine
# ─────────────────────────────────────────────────────────────

class BlenderMCPBridgeCore:
    def __init__(self):
        self.user_home = Path(os.environ.get("USERPROFILE") or Path.home())
        self.config_dir = self.user_home / ".gemini" / "config"
        self.config_file = self.config_dir / "mcp_config.json"
        self.is_active = False
        self.log_callbacks = []
        
        self.base_dir = self._detect_base_dir()
        self.check_initial_state()

    def _detect_base_dir(self) -> Path:
        """Finds directory where this script or executable resides."""
        if getattr(sys, "frozen", False):
            return Path(sys.executable).parent
        return Path(__file__).resolve().parent

    def add_log_callback(self, cb):
        self.log_callbacks.append(cb)

    def log(self, level: str, message: str):
        now_str = datetime.now().strftime("%H:%M:%S")
        entry = f"[{now_str}] [{level}] {message}"
        print(entry)
        for cb in self.log_callbacks:
            try:
                cb(entry, level)
            except Exception:
                pass

    def get_addon_source(self) -> str:
        """Returns the full source of blender_addon.py."""
        # 1. PyInstaller bundled data file
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            bundled = Path(meipass) / "blender_addon.py"
            if bundled.exists():
                try:
                    return bundled.read_text(encoding="utf-8")
                except Exception:
                    pass

        # 2. Local sibling file
        local_addon = self.base_dir / "blender_addon.py"
        if local_addon.exists():
            try:
                return local_addon.read_text(encoding="utf-8")
            except Exception:
                pass

        # 3. Embedded in-memory payload
        try:
            raw = zlib.decompress(base64.b64decode(_EMBEDDED_ADDON_PAYLOAD.encode("ascii")))
            return raw.decode("utf-8")
        except Exception as e:
            self.log("ERROR", f"Failed to decompress embedded addon payload: {e}")
            return ""

    def get_server_source(self) -> str:
        """Returns the full source of mcp_server.py."""
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            bundled = Path(meipass) / "mcp_server.py"
            if bundled.exists():
                try:
                    return bundled.read_text(encoding="utf-8")
                except Exception:
                    pass

        local_server = self.base_dir / "mcp_server.py"
        if local_server.exists():
            try:
                return local_server.read_text(encoding="utf-8")
            except Exception:
                pass

        try:
            raw = zlib.decompress(base64.b64decode(_EMBEDDED_SERVER_PAYLOAD.encode("ascii")))
            return raw.decode("utf-8")
        except Exception as e:
            self.log("ERROR", f"Failed to decompress embedded server payload: {e}")
            return ""

    def detect_blender_versions(self) -> list[str]:
        """Detects all Blender versions installed on the system."""
        versions = set()

        # Check %APPDATA%\Blender Foundation\Blender
        appdata = os.environ.get("APPDATA")
        if appdata:
            blender_root = Path(appdata) / "Blender Foundation" / "Blender"
            if blender_root.exists():
                for p in blender_root.iterdir():
                    if p.is_dir() and re.match(r"^\d+\.\d+", p.name):
                        versions.add(p.name)

        # Check Program Files
        for pf in [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")]:
            if pf:
                bf = Path(pf) / "Blender Foundation"
                if bf.exists():
                    for p in bf.iterdir():
                        if p.is_dir():
                            m = re.search(r"(\d+\.\d+)", p.name)
                            if m:
                                versions.add(m.group(1))

        # Default fallback if nothing discovered yet: 5.2 and 4.2
        if not versions:
            versions.add("5.2")

        return sorted(list(versions), reverse=True)

    def inject_addon_to_blender(self) -> list[str]:
        """Injects blender_addon.py and the autostart hook into all detected Blender versions."""
        addon_code = self.get_addon_source()
        if not addon_code:
            self.log("ERROR", "Cannot inject addon: payload is empty.")
            return []

        # Autostart hook script
        startup_script_code = (
            '"""\n'
            'Blender MCP Auto-Start Hook\n'
            'Automatically injected by Blender MCP Manager.\n'
            'Enables blender_addon and starts the socket server on port 9876.\n'
            '"""\n'
            'import bpy\n'
            'import addon_utils\n'
            'import traceback\n'
            '\n'
            'def _auto_start_blender_mcp():\n'
            '    try:\n'
            '        is_enabled, is_loaded = addon_utils.check("blender_addon")\n'
            '        if not is_enabled:\n'
            '            try:\n'
            '                addon_utils.enable("blender_addon", default_set=True)\n'
            '                print("[BlenderMCP Startup] blender_addon enabled.")\n'
            '            except Exception as e:\n'
            '                try:\n'
            '                    import blender_addon\n'
            '                    blender_addon.register()\n'
            '                except Exception:\n'
            '                    pass\n'
            '        if hasattr(bpy.types.Scene, "mcp_props"):\n'
            '            scene = bpy.context.scene\n'
            '            if scene and hasattr(scene, "mcp_props"):\n'
            '                if not scene.mcp_props.running:\n'
            '                    bpy.ops.mcp.start_server()\n'
            '                    print("[BlenderMCP Startup] MCP Server started on port 9876!")\n'
            '    except Exception as e:\n'
            '        print(f"[BlenderMCP Startup Error] {e}")\n'
            '    return None\n'
            '\n'
            'def register():\n'
            '    bpy.app.timers.register(_auto_start_blender_mcp, first_interval=0.5)\n'
            '\n'
            'def unregister():\n'
            '    pass\n'
            '\n'
            'if __name__ == "__main__":\n'
            '    register()\n'
        )

        appdata = os.environ.get("APPDATA") or str(self.user_home / "AppData" / "Roaming")
        blender_base = Path(appdata) / "Blender Foundation" / "Blender"
        detected_versions = self.detect_blender_versions()
        injected_versions = []

        for ver in detected_versions:
            ver_dir = blender_base / ver
            addons_dir = ver_dir / "scripts" / "addons"
            startup_dir = ver_dir / "scripts" / "startup"

            try:
                addons_dir.mkdir(parents=True, exist_ok=True)
                target_addon = addons_dir / "blender_addon.py"
                target_addon.write_text(addon_code, encoding="utf-8")

                startup_dir.mkdir(parents=True, exist_ok=True)
                target_startup = startup_dir / "blender_mcp_startup.py"
                target_startup.write_text(startup_script_code, encoding="utf-8")

                injected_versions.append(ver)
                self.log("SUCCESS", f"Injected addon & startup hook into Blender {ver}")
            except Exception as e:
                self.log("WARN", f"Could not inject into Blender {ver}: {e}")

        return injected_versions

    def is_addon_injected(self) -> bool:
        """Checks if blender_addon is present in at least one version folder."""
        appdata = os.environ.get("APPDATA")
        if not appdata:
            return False
        blender_base = Path(appdata) / "Blender Foundation" / "Blender"
        if not blender_base.exists():
            return False
        for p in blender_base.iterdir():
            if p.is_dir():
                target = p / "scripts" / "addons" / "blender_addon.py"
                if target.exists():
                    return True
        return False

    def find_blender_executable(self) -> Path | None:
        """Finds the newest blender.exe on the system."""
        # 1. PATH check
        p = shutil.which("blender")
        if p and Path(p).exists():
            return Path(p)

        # 2. Program Files
        for pf in [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")]:
            if pf:
                bf = Path(pf) / "Blender Foundation"
                if bf.exists():
                    for item in sorted(bf.iterdir(), reverse=True):
                        exe = item / "blender.exe"
                        if exe.exists():
                            return exe

        # 3. Steam
        for pf in [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")]:
            if pf:
                steam_blender = Path(pf) / "Steam" / "steamapps" / "common" / "Blender" / "blender.exe"
                if steam_blender.exists():
                    return steam_blender

        return None

    def is_blender_running(self) -> bool:
        """Checks if blender.exe process is currently running."""
        try:
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            out = subprocess.check_output(
                ["tasklist", "/FI", "IMAGENAME eq blender.exe", "/NH"],
                text=True,
                creationflags=flags
            )
            return "blender.exe" in out.lower()
        except Exception:
            return False

    def launch_blender(self) -> bool:
        """Launches Blender GUI."""
        exe = self.find_blender_executable()
        if not exe:
            self.log("ERROR", "Blender executable not found. Please open Blender manually.")
            return False
        try:
            subprocess.Popen([str(exe)], close_fds=True)
            self.log("SUCCESS", f"Launched Blender: {exe}")
            return True
        except Exception as e:
            self.log("ERROR", f"Failed to launch Blender: {e}")
            return False

    def test_blender_socket(self, host: str = BLENDER_HOST, port: int = BLENDER_PORT, timeout: float = 1.0) -> bool:
        """Tests if the Blender MCP addon socket server is reachable."""
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            return False

    def check_initial_state(self):
        """Reads mcp_config.json to see if 'blender' server is currently active."""
        if not self.config_file.exists():
            self.is_active = False
            return
        try:
            raw = self.config_file.read_text(encoding="utf-8")
            lines = [l for l in raw.splitlines() if not l.strip().startswith("//")]
            data = json.loads("\n".join(lines))
            self.is_active = "mcpServers" in data and "blender" in data["mcpServers"]
        except Exception:
            self.is_active = False

    def activate(self) -> bool:
        if self.is_active:
            self.log("WARN", "Blender MCP Bridge is already active.")
            return True

        try:
            self.log("INIT", "Starting Blender MCP Bridge activation...")

            # 1. Automatically inject addon and startup script into Blender
            injected = self.inject_addon_to_blender()
            if injected:
                self.log("SUCCESS", f"Add-on & startup hook injected into: {', '.join(injected)}")
            else:
                self.log("WARN", "No existing Blender directories found in AppData. Injected to default.")

            # 2. Extract persistent fallback server script to user config
            cache_dir = self.config_dir / "scripts"
            cache_dir.mkdir(parents=True, exist_ok=True)
            cached_script = cache_dir / "blender_mcp_server.py"
            server_src = self.get_server_source()
            if server_src:
                cached_script.write_text(server_src, encoding="utf-8")

            # 3. Read existing mcp_config.json safely
            self.config_dir.mkdir(parents=True, exist_ok=True)
            config_data = {}
            if self.config_file.exists():
                try:
                    raw_content = self.config_file.read_text(encoding="utf-8")
                    lines = [l for l in raw_content.splitlines() if not l.strip().startswith("//")]
                    config_data = json.loads("\n".join(lines))
                except Exception as e:
                    self.log("WARN", f"Config refreshed due to parsing notice: {e}")
                    config_data = {}

            if "mcpServers" not in config_data or not isinstance(config_data["mcpServers"], dict):
                config_data["mcpServers"] = {}

            # 4. Resolve the standalone command
            # If running as compiled PyInstaller executable:
            if getattr(sys, "frozen", False):
                exe_path = str(Path(sys.executable).resolve())
                config_data["mcpServers"]["blender"] = {
                    "command": exe_path,
                    "args": ["--server"],
                    "description": "Full Blender control via MCP — Standalone zero-dependency bridge."
                }
                self.log("CONFIG", f"Target Command: {exe_path} --server")
            else:
                # Running from python script during development
                script_path = str(Path(__file__).resolve())
                config_data["mcpServers"]["blender"] = {
                    "command": sys.executable,
                    "args": [script_path, "--server"],
                    "description": "Full Blender control via MCP — Standalone zero-dependency bridge."
                }
                self.log("CONFIG", f"Target Command: {sys.executable} {script_path} --server")

            # 5. Write back configuration
            self.config_file.write_text(json.dumps(config_data, indent=2), encoding="utf-8")
            self.log("SYS", f"Updated {self.config_file}")
            self.log("SUCCESS", "Successfully registered Blender MCP with Gemini Antigravity config!")

            # 6. Check Blender socket status
            if self.test_blender_socket():
                self.log("SUCCESS", "Blender MCP Socket is ONLINE (port 9876). Ready for AI commands!")
            else:
                if self.is_blender_running():
                    self.log("WARN", "Blender is running, but MCP socket is not active yet.")
                    self.log("DEFAULT", "-> Please restart Blender so the startup hook automatically activates.")
                else:
                    self.log("DEFAULT", "-> Blender is not running. Click 'Launch Blender' to start with MCP enabled.")

            self.is_active = True
            return True

        except Exception as e:
            self.log("ERROR", f"Activation error: {e}")
            traceback.print_exc()
            self.deactivate()
            return False

    def deactivate(self) -> bool:
        success = True
        if self.config_file.exists():
            try:
                raw_content = self.config_file.read_text(encoding="utf-8")
                lines = [l for l in raw_content.splitlines() if not l.strip().startswith("//")]
                config_data = json.loads("\n".join(lines))

                if "mcpServers" in config_data and "blender" in config_data["mcpServers"]:
                    del config_data["mcpServers"]["blender"]
                    self.config_file.write_text(json.dumps(config_data, indent=2), encoding="utf-8")
                    self.log("SYS", "Removed 'blender' from mcpServers in config.")
            except Exception as e:
                self.log("ERROR", f"Error restoring configuration: {e}")
                success = False

        self.is_active = False
        self.log("SYS", "Blender MCP Bridge deactivated.")
        return success


# ─────────────────────────────────────────────────────────────
# Modern Dark GUI
# ─────────────────────────────────────────────────────────────

class BlenderMCPManagerGUI:
    def __init__(self, root: tk.Tk, core: BlenderMCPBridgeCore):
        self.root = root
        self.core = core
        self.core.add_log_callback(self.append_log)

        self.WINDOW_WIDTH = 720
        self.WINDOW_HEIGHT = 560

        self.root.title("Blender MCP Bridge Manager")
        self.root.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}")
        self.root.resizable(False, False)
        self.root.configure(bg="#0d1117")

        self.center_window()
        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Initial UI refresh
        self.update_ui()
        self.check_system_status()

    def center_window(self):
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - self.WINDOW_WIDTH) // 2
        y = (screen_height - self.WINDOW_HEIGHT) // 2
        self.root.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}+{x}+{y}")

    def build_ui(self):
        # 1. Header Frame
        header_frame = tk.Frame(self.root, bg="#161b22", height=68, padx=20, pady=12)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        brand_container = tk.Frame(header_frame, bg="#161b22")
        brand_container.pack(side=tk.LEFT, fill=tk.Y)

        title_row = tk.Frame(brand_container, bg="#161b22")
        title_row.pack(anchor="w")

        title_lbl = tk.Label(
            title_row,
            text="Blender MCP Bridge",
            font=("Segoe UI", 13, "bold"),
            fg="#f0f6fc",
            bg="#161b22"
        )
        title_lbl.pack(side=tk.LEFT)

        tag_lbl = tk.Label(
            title_row,
            text="STANDALONE ALL-IN-ONE",
            font=("Segoe UI", 8, "bold"),
            fg="#58a6ff",
            bg="#21262d",
            padx=6,
            pady=2
        )
        tag_lbl.pack(side=tk.LEFT, padx=(8, 0))

        sub_lbl = tk.Label(
            brand_container,
            text="Zero external dependencies • Auto-injects into Blender & Gemini Antigravity",
            font=("Segoe UI", 8),
            fg="#8b949e",
            bg="#161b22"
        )
        sub_lbl.pack(anchor="w", pady=(2, 0))

        self.status_pill = tk.Label(
            header_frame,
            text="● DEACTIVATED",
            font=("Segoe UI", 9, "bold"),
            fg="#8b949e",
            bg="#21262d",
            padx=14,
            pady=6
        )
        self.status_pill.pack(side=tk.RIGHT)

        # 2. Control Card Section
        control_card = tk.Frame(self.root, bg="#161b22", padx=20, pady=14, highlightbackground="#30363d", highlightthickness=1)
        control_card.pack(fill=tk.X, padx=16, pady=(12, 6))

        card_left = tk.Frame(control_card, bg="#161b22")
        card_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        card_title = tk.Label(
            card_left,
            text="Bridge & Add-on Control",
            font=("Segoe UI", 11, "bold"),
            fg="#e6edf3",
            bg="#161b22"
        )
        card_title.pack(anchor="w")

        card_desc = tk.Label(
            card_left,
            text="One-click activates MCP, auto-injects the Blender addon, and connects Antigravity.",
            font=("Segoe UI", 8),
            fg="#8b949e",
            bg="#161b22"
        )
        card_desc.pack(anchor="w", pady=(2, 0))

        btn_group = tk.Frame(control_card, bg="#161b22")
        btn_group.pack(side=tk.RIGHT)

        self.launch_blender_btn = tk.Button(
            btn_group,
            text="🚀 Launch Blender",
            font=("Segoe UI", 9, "bold"),
            bg="#1f6feb",
            fg="#ffffff",
            activebackground="#388bfd",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=14,
            pady=7,
            cursor="hand2",
            command=self.on_launch_blender
        )
        self.launch_blender_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.action_btn = tk.Button(
            btn_group,
            text="▶  Activate MCP",
            font=("Segoe UI", 10, "bold"),
            bg="#238636",
            fg="#ffffff",
            activebackground="#2ea043",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=18,
            pady=7,
            cursor="hand2",
            command=self.toggle_state
        )
        self.action_btn.pack(side=tk.LEFT)

        # 3. Status Badges & Quick Tools Bar
        action_bar = tk.Frame(self.root, bg="#0d1117", padx=16)
        action_bar.pack(fill=tk.X, pady=(2, 6))

        # Socket status badge
        self.socket_indicator = tk.Label(
            action_bar,
            text="● Socket: Checking...",
            font=("Segoe UI", 8, "bold"),
            fg="#8b949e",
            bg="#161b22",
            padx=10,
            pady=4,
            highlightbackground="#30363d",
            highlightthickness=1
        )
        self.socket_indicator.pack(side=tk.LEFT)

        # Addon status badge
        self.addon_indicator = tk.Label(
            action_bar,
            text="● Addon: Checking...",
            font=("Segoe UI", 8, "bold"),
            fg="#8b949e",
            bg="#161b22",
            padx=10,
            pady=4,
            highlightbackground="#30363d",
            highlightthickness=1
        )
        self.addon_indicator.pack(side=tk.LEFT, padx=(6, 0))

        test_socket_btn = tk.Button(
            action_bar,
            text="⚡ Probe Socket",
            font=("Segoe UI", 8),
            fg="#c9d1d9",
            bg="#21262d",
            activebackground="#30363d",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=8,
            pady=3,
            cursor="hand2",
            command=self.check_system_status
        )
        test_socket_btn.pack(side=tk.LEFT, padx=(8, 0))

        reinject_btn = tk.Button(
            action_bar,
            text="⚡ Re-Inject Addon",
            font=("Segoe UI", 8),
            fg="#58a6ff",
            bg="#21262d",
            activebackground="#30363d",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=8,
            pady=3,
            cursor="hand2",
            command=self.on_reinject_addon
        )
        reinject_btn.pack(side=tk.LEFT, padx=(6, 0))

        open_cfg_btn = tk.Button(
            action_bar,
            text="📂 Gemini Config",
            font=("Segoe UI", 8),
            fg="#c9d1d9",
            bg="#21262d",
            activebackground="#30363d",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            padx=8,
            pady=3,
            cursor="hand2",
            command=self.open_gemini_config
        )
        open_cfg_btn.pack(side=tk.RIGHT)

        # 4. Terminal Console
        console_bar = tk.Frame(self.root, bg="#0d1117", padx=18)
        console_bar.pack(fill=tk.X, pady=(2, 4))

        console_title = tk.Label(
            console_bar,
            text="TERMINAL LOGS",
            font=("Segoe UI", 8, "bold"),
            fg="#7d8590",
            bg="#0d1117"
        )
        console_title.pack(side=tk.LEFT)

        clear_btn = tk.Button(
            console_bar,
            text="Clear",
            font=("Segoe UI", 8),
            fg="#7d8590",
            bg="#161b22",
            activebackground="#21262d",
            activeforeground="#f0f6fc",
            relief=tk.FLAT,
            padx=8,
            pady=1,
            cursor="hand2",
            command=self.clear_logs
        )
        clear_btn.pack(side=tk.RIGHT)

        log_container = tk.Frame(self.root, bg="#010409", highlightbackground="#30363d", highlightthickness=1)
        log_container.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 8))

        self.log_text = tk.Text(
            log_container,
            bg="#010409",
            fg="#7ee787",
            insertbackground="#58a6ff",
            font=("Consolas", 9),
            relief=tk.FLAT,
            wrap=tk.WORD,
            padx=10,
            pady=8
        )
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(log_container, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)

        self.log_text.tag_config("SUCCESS", foreground="#7ee787")
        self.log_text.tag_config("ERROR", foreground="#f85149")
        self.log_text.tag_config("WARN", foreground="#e3b341")
        self.log_text.tag_config("CONFIG", foreground="#58a6ff")
        self.log_text.tag_config("INIT", foreground="#d2a8ff")
        self.log_text.tag_config("SYS", foreground="#79c0ff")
        self.log_text.tag_config("DEFAULT", foreground="#8b949e")

        # 5. Footer
        footer = tk.Frame(self.root, bg="#161b22", height=38, padx=20)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        footer.pack_propagate(False)

        author_lbl = tk.Label(
            footer,
            text="⚡ Made by SRIYO GOD",
            font=("Segoe UI", 9, "bold"),
            fg="#d2a8ff",
            bg="#161b22"
        )
        author_lbl.pack(side=tk.LEFT, pady=8)

        version_lbl = tk.Label(
            footer,
            text="v3.0 • Standalone All-In-One",
            font=("Segoe UI", 8),
            fg="#6e7681",
            bg="#161b22"
        )
        version_lbl.pack(side=tk.LEFT, padx=(12, 0), pady=8)

        exit_btn = tk.Button(
            footer,
            text="Exit",
            font=("Segoe UI", 8, "bold"),
            bg="#21262d",
            fg="#c9d1d9",
            activebackground="#30363d",
            activeforeground="#f0f6fc",
            relief=tk.FLAT,
            padx=14,
            pady=2,
            cursor="hand2",
            command=self.on_close
        )
        exit_btn.pack(side=tk.RIGHT, pady=6)

        self.core.log("INIT", "Blender MCP Bridge Manager initialized.")
        vers = self.core.detect_blender_versions()
        self.core.log("CONFIG", f"Detected Blender versions: {', '.join(vers) if vers else 'None'}")
        if self.core.is_active:
            self.core.log("SUCCESS", "Blender MCP server is currently ACTIVE in Gemini config.")
        else:
            self.core.log("DEFAULT", "Click 'Activate MCP' to inject addon and configure Google Antigravity.")

    def clear_logs(self):
        self.log_text.delete("1.0", tk.END)

    def append_log(self, msg: str, level: str = "DEFAULT"):
        def _insert():
            tag = level if level in ["SUCCESS", "ERROR", "WARN", "CONFIG", "INIT", "SYS"] else "DEFAULT"
            self.log_text.insert(tk.END, f"{msg}\n", tag)
            self.log_text.see(tk.END)
        self.root.after(0, _insert)

    def check_system_status(self):
        # 1. Socket probe
        is_online = self.core.test_blender_socket()
        if is_online:
            self.socket_indicator.config(text="● Socket: ONLINE (9876)", fg="#7ee787")
            self.core.log("SUCCESS", "Socket probe: Blender server is running on localhost:9876")
        else:
            self.socket_indicator.config(text="○ Socket: OFFLINE", fg="#f85149")
            if self.core.is_blender_running():
                self.core.log("WARN", "Socket probe: Blender is running, but socket 9876 is OFFLINE.")
            else:
                self.core.log("DEFAULT", "Socket probe: Blender is not running.")

        # 2. Addon injection status
        if self.core.is_addon_injected():
            vers = self.core.detect_blender_versions()
            ver_text = f"v{vers[0]}" if vers else "OK"
            self.addon_indicator.config(text=f"● Addon: Injected ({ver_text})", fg="#7ee787")
        else:
            self.addon_indicator.config(text="○ Addon: Not Injected", fg="#e3b341")

    def on_reinject_addon(self):
        injected = self.core.inject_addon_to_blender()
        if injected:
            self.check_system_status()
            messagebox.showinfo("Addon Injected", f"Successfully injected blender_addon.py and startup hook into Blender:\n\n{', '.join(injected)}")
        else:
            messagebox.showwarning("Notice", "Could not locate any Blender directories in AppData.")

    def on_launch_blender(self):
        success = self.core.launch_blender()
        if success:
            # Poll status in 3 seconds
            self.root.after(3000, self.check_system_status)

    def open_gemini_config(self):
        cfg = self.core.config_file
        if not cfg.exists():
            cfg.parent.mkdir(parents=True, exist_ok=True)
            cfg.write_text(json.dumps({"mcpServers": {}}, indent=2), encoding="utf-8")
        try:
            os.startfile(str(cfg))
            self.core.log("SYS", f"Opened config: {cfg}")
        except Exception as e:
            self.core.log("ERROR", f"Could not open config: {e}")

    def update_ui(self):
        if self.core.is_active:
            self.status_pill.config(text="● ACTIVE & INJECTED", bg="#238636", fg="#ffffff")
            self.action_btn.config(
                text="⏹  Deactivate MCP",
                bg="#da3633",
                fg="#ffffff",
                activebackground="#f85149",
                activeforeground="#ffffff"
            )
        else:
            self.status_pill.config(text="○ DEACTIVATED", bg="#21262d", fg="#8b949e")
            self.action_btn.config(
                text="▶  Activate MCP",
                bg="#238636",
                fg="#ffffff",
                activebackground="#2ea043",
                activeforeground="#ffffff"
            )

    def toggle_state(self):
        if self.core.is_active:
            self.core.deactivate()
        else:
            self.core.activate()
        self.update_ui()
        self.check_system_status()

    def on_close(self):
        self.root.destroy()


# ─────────────────────────────────────────────────────────────
# CLI Mode
# ─────────────────────────────────────────────────────────────

def run_cli(core: BlenderMCPBridgeCore):
    """Headless CLI mode for environments without Tkinter."""
    print("========================================")
    print(" Blender MCP Bridge Manager")
    print(" Made by SRIYO GOD")
    print("========================================")
    if core.activate():
        print("\n[ACTIVE] Blender MCP is injected into Gemini config.")
        print("Press Ctrl+C or Enter to deactivate and exit...")
        try:
            input()
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            core.deactivate()
            print("Deactivated successfully. Goodbye!")
    else:
        print("Failed to activate MCP bridge.")
        sys.exit(1)


# ─────────────────────────────────────────────────────────────
# Main Entry Point
# ─────────────────────────────────────────────────────────────

def main():
    # 1. Check for MCP Server Mode (invoked by Antigravity / Gemini)
    if "--server" in sys.argv or "--mcp-server" in sys.argv or (len(sys.argv) > 1 and sys.argv[1] == "server"):
        run_mcp_server()
        return

    core = BlenderMCPBridgeCore()

    # 2. Non-blocking one-shot CLI commands
    if "--activate" in sys.argv:
        if core.activate():
            print("Successfully activated Blender MCP.")
            sys.exit(0)
        else:
            print("Failed to activate Blender MCP.")
            sys.exit(1)

    if "--deactivate" in sys.argv:
        if core.deactivate():
            print("Successfully deactivated Blender MCP.")
            sys.exit(0)
        else:
            print("Failed to deactivate Blender MCP.")
            sys.exit(1)

    # 3. Interactive CLI or GUI Mode
    def emergency_cleanup(*args):
        sys.exit(0)

    atexit.register(emergency_cleanup)
    try:
        signal.signal(signal.SIGINT, emergency_cleanup)
        signal.signal(signal.SIGTERM, emergency_cleanup)
    except Exception:
        pass

    if "--cli" in sys.argv or not HAS_TKINTER:
        run_cli(core)
    else:
        try:
            root = tk.Tk()
            app = BlenderMCPManagerGUI(root, core)
            root.mainloop()
        except Exception as e:
            print(f"[GUI Notice] ({e}). Falling back to CLI mode.")
            run_cli(core)


if __name__ == "__main__":
    main()
