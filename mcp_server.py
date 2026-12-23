#!/usr/bin/env python3
"""
Blender MCP Server — bridges Antigravity (MCP client) to the Blender socket addon.

Protocol:
  - MCP client (Antigravity) communicates via stdio using JSON-RPC 2.0
  - This server forwards commands to Blender via TCP socket (localhost:9876)
  - Newline-delimited JSON is used on the socket channel

Requirements: Python 3.8+  (no extra packages needed)
"""

import sys
import json
import socket
import threading
import time
import traceback

# ──────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────

BLENDER_HOST = "localhost"
BLENDER_PORT = 9876
SOCKET_TIMEOUT = 30  # seconds


# ──────────────────────────────────────────────
# Blender Socket Client
# ──────────────────────────────────────────────

class BlenderClient:
    """Persistent TCP connection to the Blender addon server."""

    def __init__(self):
        self._sock: socket.socket | None = None
        self._lock = threading.Lock()

    def _connect(self):
        if self._sock is not None:
            return
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.settimeout(SOCKET_TIMEOUT)
        self._sock.connect((BLENDER_HOST, BLENDER_PORT))

    def send_command(self, command: str, params: dict) -> dict:
        with self._lock:
            try:
                self._connect()
                payload = json.dumps({"command": command, "params": params}) + "\n"
                self._sock.sendall(payload.encode("utf-8"))
                # Read response (newline terminated)
                response_bytes = b""
                while b"\n" not in response_bytes:
                    chunk = self._sock.recv(65536)
                    if not chunk:
                        raise ConnectionError("Blender closed the connection")
                    response_bytes += chunk
                return json.loads(response_bytes.split(b"\n")[0])
            except Exception:
                # Reset connection on error
                if self._sock:
                    try:
                        self._sock.close()
                    except Exception:
                        pass
                self._sock = None
                raise


_blender = BlenderClient()


# ──────────────────────────────────────────────
# Tool Definitions
# ──────────────────────────────────────────────

TOOLS = [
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
        "description": "Create a new object in Blender. Types: CUBE, SPHERE, CYLINDER, CONE, TORUS, PLANE, CIRCLE, MONKEY, EMPTY, CAMERA, LIGHT, ARMATURE, TEXT, CURVE.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "obj_type": {"type": "string", "description": "Object type (e.g. CUBE, SPHERE, LIGHT)"},
                "name": {"type": "string", "description": "Optional name for the new object"},
                "location": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "[x, y, z] location in world space",
                },
            },
            "required": ["obj_type"],
        },
    },
    {
        "name": "blender_delete_object",
        "description": "Delete an object from the Blender scene by name.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    },
    {
        "name": "blender_transform_object",
        "description": "Move, rotate, or scale a Blender object. Rotation is in radians (Euler XYZ).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "location": {"type": "array", "items": {"type": "number"}, "description": "[x,y,z]"},
                "rotation": {"type": "array", "items": {"type": "number"}, "description": "Euler [rx,ry,rz] in radians"},
                "scale": {"type": "array", "items": {"type": "number"}, "description": "[sx,sy,sz]"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "blender_set_material",
        "description": "Apply a Principled BSDF material with a given RGBA color to a Blender object.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "obj_name": {"type": "string"},
                "color": {"type": "array", "items": {"type": "number"}, "description": "[r,g,b] or [r,g,b,a] in 0-1 range"},
                "material_name": {"type": "string", "description": "Optional material name"},
            },
            "required": ["obj_name", "color"],
        },
    },
    {
        "name": "blender_render",
        "description": "Trigger a render in Blender. Optionally save to a filepath and set resolution.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Output file path (e.g. C:/renders/out.png)"},
                "resolution_x": {"type": "integer"},
                "resolution_y": {"type": "integer"},
            },
            "required": [],
        },
    },
    {
        "name": "blender_save_file",
        "description": "Save the current Blender .blend file. Optionally save to a new path.",
        "inputSchema": {
            "type": "object",
            "properties": {"filepath": {"type": "string", "description": "Optional path to save as a new file"}},
            "required": [],
        },
    },
    {
        "name": "blender_list_collections",
        "description": "List all collections in the Blender scene along with their objects.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "blender_set_keyframe",
        "description": "Insert a keyframe on an object for a given data_path at a specific frame.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "obj_name": {"type": "string"},
                "frame": {"type": "integer"},
                "data_path": {"type": "string", "description": "e.g. 'location', 'rotation_euler', 'scale'"},
                "index": {"type": "integer", "description": "-1 for all channels"},
            },
            "required": ["obj_name", "frame"],
        },
    },
    {
        "name": "blender_select_object",
        "description": "Select an object in Blender and make it active.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "deselect_others": {"type": "boolean", "default": True},
            },
            "required": ["name"],
        },
    },
    {
        "name": "blender_join_objects",
        "description": "Join multiple mesh objects into one.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "names": {"type": "array", "items": {"type": "string"}, "description": "List of object names to join"},
                "target_name": {"type": "string", "description": "Optional name for the result"},
            },
            "required": ["names"],
        },
    },
    {
        "name": "blender_set_frame",
        "description": "Set the current frame of the Blender timeline.",
        "inputSchema": {
            "type": "object",
            "properties": {"frame": {"type": "integer"}},
            "required": ["frame"],
        },
    },
    {
        "name": "blender_apply_modifier",
        "description": "Add and configure a modifier on a Blender object (e.g. SUBSURF, MIRROR, SOLIDIFY, BOOLEAN, ARRAY, BEVEL, DECIMATE, REMESH, SKIN, WELD).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "obj_name": {"type": "string"},
                "modifier_type": {"type": "string", "description": "Blender modifier type identifier"},
            },
            "required": ["obj_name", "modifier_type"],
        },
    },
    {
        "name": "blender_get_viewport_screenshot",
        "description": "Capture a live screenshot of the active Blender 3D Viewport and return the image for visual inspection.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Optional output PNG path"},
                "max_size": {"type": "integer", "description": "Max dimension hint (default 800)"},
            },
            "required": [],
        },
    },
    {
        "name": "blender_get_polyhaven_categories",
        "description": "List available Poly Haven asset categories (hdris, textures, models).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_type": {"type": "string", "description": "hdris, textures, or models", "default": "hdris"},
            },
            "required": [],
        },
    },
    {
        "name": "blender_search_polyhaven_assets",
        "description": "Search Poly Haven HDRIs, PBR textures, or 3D models.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_type": {"type": "string", "description": "all, hdris, textures, or models", "default": "all"},
                "categories": {"type": "string", "description": "Optional comma-separated category filter"},
                "query": {"type": "string", "description": "Optional search keyword"},
            },
            "required": [],
        },
    },
    {
        "name": "blender_download_polyhaven_asset",
        "description": "Download and import a Poly Haven HDRI, texture, or model directly into Blender.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "asset_id": {"type": "string"},
                "asset_type": {"type": "string", "description": "hdris, textures, or models"},
                "resolution": {"type": "string", "default": "1k"},
                "file_format": {"type": "string"},
            },
            "required": ["asset_id", "asset_type"],
        },
    },
    {
        "name": "blender_set_texture",
        "description": "Apply a Poly Haven texture (by asset_id) to a Blender object.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "object_name": {"type": "string"},
                "texture_id": {"type": "string"},
            },
            "required": ["object_name", "texture_id"],
        },
    },
]

# Map tool name -> blender command (includes ahujasid/blender-mcp aliases for blender-skills)
TOOL_TO_COMMAND = {
    "blender_get_scene_info": "get_scene_info",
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
    "blender_get_viewport_screenshot": "get_viewport_screenshot",
    "blender_get_polyhaven_categories": "get_polyhaven_categories",
    "blender_search_polyhaven_assets": "search_polyhaven_assets",
    "blender_download_polyhaven_asset": "download_polyhaven_asset",
    "blender_set_texture": "set_texture",
    # Compatibility aliases used by blender-skills
    "get_scene_info": "get_scene_info",
    "get_object_info": "get_object_info",
    "execute_blender_code": "execute_python",
    "get_viewport_screenshot": "get_viewport_screenshot",
    "get_polyhaven_categories": "get_polyhaven_categories",
    "search_polyhaven_assets": "search_polyhaven_assets",
    "download_polyhaven_asset": "download_polyhaven_asset",
    "set_texture": "set_texture",
}


# ──────────────────────────────────────────────
# MCP JSON-RPC 2.0 Stdio Server
# ──────────────────────────────────────────────

def send(obj: dict):
    """Write a JSON-RPC message to stdout."""
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def make_error(code: int, message: str, req_id=None) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle_request(req: dict) -> dict | None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params", {})

    # ── initialize ──────────────────────────────
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "blender-mcp", "version": "1.0.0"},
                "capabilities": {"tools": {}},
            },
        }

    # ── notifications (no response) ─────────────
    if method == "notifications/initialized":
        return None

    # ── tools/list ──────────────────────────────
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    # ── tools/call ──────────────────────────────
    if method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments", {})

        command = TOOL_TO_COMMAND.get(tool_name)
        if command is None:
            return make_error(-32601, f"Unknown tool '{tool_name}'", req_id)

        try:
            blender_resp = _blender.send_command(command, tool_args)
        except ConnectionRefusedError:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": "ERROR: Cannot connect to Blender. Make sure the MCP Server is running inside Blender (MCP panel > Start MCP Server)."}],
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
            content = [{"type": "text", "text": f"Blender error:\n{blender_resp['error']}"}]
            is_error = True
        else:
            res = blender_resp.get("result", blender_resp)
            if isinstance(res, dict) and "base64_png" in res:
                b64 = res.pop("base64_png")
                content = [
                    {"type": "text", "text": json.dumps(res, indent=2)},
                    {"type": "image", "data": b64, "mimeType": "image/png"},
                ]
            else:
                content = [{"type": "text", "text": json.dumps(res, indent=2)}]
            is_error = False

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": content,
                "isError": is_error,
            },
        }

    # ── ping ────────────────────────────────────
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    # ── unknown method ───────────────────────────
    if req_id is not None:
        return make_error(-32601, f"Method not found: {method}", req_id)
    return None


def main():
    print("[BlenderMCP] MCP server started. Waiting for messages via stdio...", file=sys.stderr)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            send(make_error(-32700, f"Parse error: {e}"))
            continue
        try:
            resp = handle_request(req)
            if resp is not None:
                send(resp)
        except Exception:
            send(make_error(-32603, traceback.format_exc(), req.get("id")))


if __name__ == "__main__":
    main()
