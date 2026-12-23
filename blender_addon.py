"""
Blender MCP Addon — Socket server that runs inside Blender.
Install via Edit > Preferences > Add-ons > Install…
Then enable "Interface: Blender MCP Server".
"""

bl_info = {
    "name": "Blender MCP Server",
    "author": "Antigravity",
    "version": (1, 0, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > MCP",
    "description": "Runs a local TCP socket server so Antigravity can control Blender via MCP",
    "category": "Interface",
}

import bpy
import socket
import threading
import json
import traceback
import math
import os
from bpy.props import IntProperty, BoolProperty


# ──────────────────────────────────────────────
# Command Handlers
# ──────────────────────────────────────────────

def _scene_info():
    """Return a summary of the current scene."""
    scene = bpy.context.scene
    objects = []
    for obj in scene.objects:
        obj_data = {
            "name": obj.name,
            "type": obj.type,
            "location": list(obj.location),
            "rotation_euler": list(obj.rotation_euler),
            "scale": list(obj.scale),
            "visible": obj.visible_get(),
        }
        if obj.type == "MESH" and obj.data:
            obj_data["vertices"] = len(obj.data.vertices)
            obj_data["polygons"] = len(obj.data.polygons)
        objects.append(obj_data)
    return {
        "name": scene.name,
        "frame_current": scene.frame_current,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "object_count": len(scene.objects),
        "objects": objects,
    }


def _get_object_info(name: str):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise ValueError(f"Object '{name}' not found")
    info = {
        "name": obj.name,
        "type": obj.type,
        "location": list(obj.location),
        "rotation_euler": list(obj.rotation_euler),
        "scale": list(obj.scale),
        "visible": obj.visible_get(),
        "parent": obj.parent.name if obj.parent else None,
        "children": [c.name for c in obj.children],
    }
    if obj.data and hasattr(obj.data, "materials"):
        info["materials"] = [m.name if m else None for m in obj.data.materials]
    return info


def _execute_python(code: str):
    """Execute arbitrary bpy Python code and return stdout / result."""
    import io, sys
    old_stdout = sys.stdout
    sys.stdout = buf = io.StringIO()
    local_ns = {"bpy": bpy, "math": math}
    try:
        exec(compile(code, "<mcp>", "exec"), local_ns)
        output = buf.getvalue()
        result = local_ns.get("result", None)
        return {"stdout": output, "result": result}
    finally:
        sys.stdout = old_stdout


def _create_object(obj_type: str, name: str = None, location=(0, 0, 0)):
    type_map = {
        "CUBE": bpy.ops.mesh.primitive_cube_add,
        "SPHERE": bpy.ops.mesh.primitive_uv_sphere_add,
        "CYLINDER": bpy.ops.mesh.primitive_cylinder_add,
        "CONE": bpy.ops.mesh.primitive_cone_add,
        "TORUS": bpy.ops.mesh.primitive_torus_add,
        "PLANE": bpy.ops.mesh.primitive_plane_add,
        "CIRCLE": bpy.ops.mesh.primitive_circle_add,
        "MONKEY": bpy.ops.mesh.primitive_monkey_add,
        "EMPTY": bpy.ops.object.empty_add,
        "CAMERA": bpy.ops.object.camera_add,
        "LIGHT": bpy.ops.object.light_add,
        "ARMATURE": bpy.ops.object.armature_add,
        "TEXT": bpy.ops.object.text_add,
        "CURVE": bpy.ops.curve.primitive_bezier_curve_add,
    }
    op = type_map.get(obj_type.upper())
    if op is None:
        raise ValueError(f"Unknown object type '{obj_type}'. Valid: {list(type_map)}")
    op(location=tuple(location))
    obj = bpy.context.active_object
    if name:
        obj.name = name
        if obj.data:
            obj.data.name = name
    return {"name": obj.name, "type": obj.type, "location": list(obj.location)}


def _delete_object(name: str):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise ValueError(f"Object '{name}' not found")
    bpy.data.objects.remove(obj, do_unlink=True)
    return {"deleted": name}


def _transform_object(name: str, location=None, rotation=None, scale=None):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise ValueError(f"Object '{name}' not found")
    if location is not None:
        obj.location = tuple(location)
    if rotation is not None:
        obj.rotation_euler = tuple(rotation)
    if scale is not None:
        obj.scale = tuple(scale)
    return {
        "name": obj.name,
        "location": list(obj.location),
        "rotation_euler": list(obj.rotation_euler),
        "scale": list(obj.scale),
    }


def _set_material(obj_name: str, color: list, material_name: str = None):
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        raise ValueError(f"Object '{obj_name}' not found")
    mat_name = material_name or f"{obj_name}_MCP_Mat"
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        r, g, b = color[:3]
        a = color[3] if len(color) > 3 else 1.0
        bsdf.inputs["Base Color"].default_value = (r, g, b, a)
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return {"material": mat_name, "color": color}


def _render(filepath: str = None, resolution_x: int = None, resolution_y: int = None):
    scene = bpy.context.scene
    if resolution_x:
        scene.render.resolution_x = resolution_x
    if resolution_y:
        scene.render.resolution_y = resolution_y
    if filepath:
        scene.render.filepath = filepath
    bpy.ops.render.render(write_still=bool(filepath))
    return {
        "rendered": True,
        "filepath": scene.render.filepath,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
    }


def _save_file(filepath: str = None):
    if filepath:
        bpy.ops.wm.save_as_mainfile(filepath=filepath)
    else:
        bpy.ops.wm.save_mainfile()
    return {"saved": True, "filepath": bpy.data.filepath}


def _list_collections():
    cols = []
    for col in bpy.data.collections:
        cols.append({
            "name": col.name,
            "objects": [o.name for o in col.objects],
        })
    return {"collections": cols}


def _set_keyframe(obj_name: str, frame: int, data_path: str = "location", index: int = -1):
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        raise ValueError(f"Object '{obj_name}' not found")
    obj.keyframe_insert(data_path=data_path, frame=frame, index=index)
    return {"object": obj_name, "keyframe": frame, "data_path": data_path}


def _select_object(name: str, deselect_others: bool = True):
    if deselect_others:
        bpy.ops.object.select_all(action="DESELECT")
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise ValueError(f"Object '{name}' not found")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return {"selected": name}


def _join_objects(names: list, target_name: str = None):
    bpy.ops.object.select_all(action="DESELECT")
    for n in names:
        o = bpy.data.objects.get(n)
        if o:
            o.select_set(True)
    if names:
        bpy.context.view_layer.objects.active = bpy.data.objects.get(names[0])
    bpy.ops.object.join()
    obj = bpy.context.active_object
    if target_name:
        obj.name = target_name
    return {"joined_into": obj.name}


def _set_frame(frame: int):
    bpy.context.scene.frame_set(frame)
    return {"frame": bpy.context.scene.frame_current}


def _apply_modifier(obj_name: str, modifier_type: str, **kwargs):
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        raise ValueError(f"Object '{obj_name}' not found")
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name=modifier_type, type=modifier_type)
    for k, v in kwargs.items():
        if hasattr(mod, k):
            setattr(mod, k, v)
    return {"object": obj_name, "modifier": modifier_type}


def _get_viewport_screenshot(filepath: str = None, max_size: int = 800):
    """Capture the active 3D Viewport as a PNG and return filepath + base64."""
    import base64
    import tempfile

    if not filepath:
        fd, filepath = tempfile.mkstemp(prefix="blender_viewport_", suffix=".png")
        os.close(fd)

    area_3d = None
    win = bpy.context.window
    if win and win.screen:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area_3d = area
                break

    if area_3d is not None:
        region = next((r for r in area_3d.regions if r.type == "WINDOW"), None)
        override = {"window": win, "screen": win.screen, "area": area_3d}
        if region:
            override["region"] = region
        with bpy.context.temp_override(**override):
            bpy.ops.screen.screenshot_area(filepath=filepath)
    else:
        bpy.ops.screen.screenshot(filepath=filepath)

    with open(filepath, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return {"filepath": filepath, "base64_png": b64}


def _polyhaven_fetch_json(url: str):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "BlenderMCP/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_polyhaven_categories(asset_type: str = "hdris"):
    return _polyhaven_fetch_json(f"https://api.polyhaven.com/categories/{asset_type}")


def _search_polyhaven_assets(asset_type: str = "all", categories: str = None, query: str = None):
    url = f"https://api.polyhaven.com/assets?t={asset_type}"
    if categories:
        url += f"&c={categories}"
    data = _polyhaven_fetch_json(url)
    q = (query or "").strip().lower()
    items = []
    for asset_id, info in data.items():
        name = str(info.get("name", asset_id))
        tags = " ".join(info.get("tags", []))
        if not q or q in asset_id.lower() or q in name.lower() or q in tags.lower():
            items.append({
                "id": asset_id,
                "name": name,
                "type": info.get("type"),
                "categories": info.get("categories", []),
                "download_count": info.get("download_count", 0),
            })
    items.sort(key=lambda x: x["download_count"], reverse=True)
    return {"count": len(items), "assets": items[:25]}


def _download_polyhaven_asset(asset_id: str, asset_type: str, resolution: str = "1k", file_format: str = None):
    import tempfile
    import urllib.request

    files_data = _polyhaven_fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    tmp_dir = tempfile.mkdtemp(prefix=f"polyhaven_{asset_id}_")

    if asset_type == "hdris":
        fmt = file_format or "hdr"
        url = files_data["hdri"][resolution][fmt]["url"]
        dest = os.path.join(tmp_dir, f"{asset_id}_{resolution}.{fmt}")
        urllib.request.urlretrieve(url, dest)
        world = bpy.context.scene.world or bpy.data.worlds.new("World")
        bpy.context.scene.world = world
        world.use_nodes = True
        nodes = world.node_tree.nodes
        links = world.node_tree.links
        nodes.clear()
        bg = nodes.new("ShaderNodeBackground")
        env = nodes.new("ShaderNodeTexEnvironment")
        out = nodes.new("ShaderNodeOutputWorld")
        env.image = bpy.data.images.load(dest)
        links.new(env.outputs["Color"], bg.inputs["Color"])
        links.new(bg.outputs["Background"], out.inputs["Surface"])
        return {"imported": asset_id, "type": "hdri", "filepath": dest}

    if asset_type == "models":
        fmt = file_format or "gltf"
        entry = files_data.get(fmt, {}).get(resolution, {}).get(fmt, {})
        if not entry or "url" not in entry:
            raise ValueError(f"Model format '{fmt}' at '{resolution}' not available for '{asset_id}'")
        dest = os.path.join(tmp_dir, f"{asset_id}.{fmt}")
        urllib.request.urlretrieve(entry["url"], dest)
        for inc_rel, inc_info in entry.get("include", {}).items():
            inc_dest = os.path.join(tmp_dir, inc_rel)
            os.makedirs(os.path.dirname(inc_dest), exist_ok=True)
            urllib.request.urlretrieve(inc_info["url"], inc_dest)
        if fmt in ("gltf", "glb"):
            bpy.ops.import_scene.gltf(filepath=dest)
        elif fmt == "fbx":
            bpy.ops.import_scene.fbx(filepath=dest)
        return {"imported": asset_id, "type": "model", "filepath": dest}

    # textures
    fmt = file_format or "jpg"
    downloaded = {}
    for map_name, res_dict in files_data.items():
        if isinstance(res_dict, dict) and resolution in res_dict and fmt in res_dict[resolution]:
            url = res_dict[resolution][fmt]["url"]
            dest = os.path.join(tmp_dir, f"{asset_id}_{map_name}.{fmt}")
            urllib.request.urlretrieve(url, dest)
            downloaded[map_name] = dest
    mat = bpy.data.materials.get(asset_id) or bpy.data.materials.new(name=asset_id)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    for map_name, img_path in downloaded.items():
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(img_path)
        lname = map_name.lower()
        if bsdf and ("diff" in lname or "col" in lname):
            mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        elif bsdf and "rough" in lname:
            tex.image.colorspace_settings.name = "Non-Color"
            mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Roughness"])
    return {"imported": asset_id, "type": "texture", "material": mat.name, "maps": list(downloaded.keys())}


def _set_texture(object_name: str, texture_id: str):
    obj = bpy.data.objects.get(object_name)
    if obj is None:
        raise ValueError(f"Object '{object_name}' not found")
    mat = bpy.data.materials.get(texture_id)
    if mat is None:
        res = _download_polyhaven_asset(texture_id, "textures")
        mat = bpy.data.materials.get(res["material"])
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return {"object": object_name, "material": mat.name}


# ──────────────────────────────────────────────
# Dispatch Table
# ──────────────────────────────────────────────

HANDLERS = {
    "scene_info": lambda p: _scene_info(),
    "get_scene_info": lambda p: _scene_info(),
    "get_object_info": lambda p: _get_object_info(**p),
    "execute_python": lambda p: _execute_python(**p),
    "create_object": lambda p: _create_object(**p),
    "delete_object": lambda p: _delete_object(**p),
    "transform_object": lambda p: _transform_object(**p),
    "set_material": lambda p: _set_material(**p),
    "render": lambda p: _render(**p),
    "save_file": lambda p: _save_file(**p),
    "list_collections": lambda p: _list_collections(),
    "set_keyframe": lambda p: _set_keyframe(**p),
    "select_object": lambda p: _select_object(**p),
    "join_objects": lambda p: _join_objects(**p),
    "set_frame": lambda p: _set_frame(**p),
    "apply_modifier": lambda p: _apply_modifier(**p),
    "get_viewport_screenshot": lambda p: _get_viewport_screenshot(**p),
    "get_polyhaven_categories": lambda p: _get_polyhaven_categories(**p),
    "search_polyhaven_assets": lambda p: _search_polyhaven_assets(**p),
    "download_polyhaven_asset": lambda p: _download_polyhaven_asset(**p),
    "set_texture": lambda p: _set_texture(**p),
}


# ──────────────────────────────────────────────
# Socket Server
# ──────────────────────────────────────────────

class BlenderMCPServer:
    def __init__(self, host="localhost", port=9876):
        self.host = host
        self.port = port
        self._server_socket = None
        self._thread = None
        self._running = False

    def start(self):
        if self._running:
            return
        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_socket.bind((self.host, self.port))
        self._server_socket.listen(5)
        self._running = True
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()
        print(f"[BlenderMCP] Server started on {self.host}:{self.port}")

    def stop(self):
        self._running = False
        if self._server_socket:
            try:
                self._server_socket.close()
            except Exception:
                pass
        print("[BlenderMCP] Server stopped")

    def _accept_loop(self):
        while self._running:
            try:
                conn, addr = self._server_socket.accept()
                t = threading.Thread(target=self._handle_client, args=(conn,), daemon=True)
                t.start()
            except Exception:
                if self._running:
                    traceback.print_exc()

    def _handle_client(self, conn: socket.socket):
        with conn:
            buffer = b""
            while True:
                try:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    buffer += chunk
                    # Messages are newline-delimited JSON
                    while b"\n" in buffer:
                        line, buffer = buffer.split(b"\n", 1)
                        if line.strip():
                            response = self._process(line.decode("utf-8"))
                            conn.sendall((json.dumps(response) + "\n").encode("utf-8"))
                except Exception:
                    traceback.print_exc()
                    break

    def _process(self, raw: str) -> dict:
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as e:
            return {"error": f"Invalid JSON: {e}"}

        cmd = req.get("command", "")
        params = req.get("params", {})

        handler = HANDLERS.get(cmd)
        if handler is None:
            return {"error": f"Unknown command '{cmd}'. Available: {sorted(HANDLERS)}"}

        result_container = {}
        if getattr(bpy.app, "background", False):
            try:
                result_container["data"] = handler(params)
            except Exception as exc:
                result_container["error"] = traceback.format_exc()
        else:
            event = threading.Event()

            def run_on_main():
                try:
                    result_container["data"] = handler(params)
                except Exception as exc:
                    result_container["error"] = traceback.format_exc()
                finally:
                    event.set()
                return None  # removes the timer

            bpy.app.timers.register(run_on_main, first_interval=0.0)
            event.wait(timeout=30)

        if "error" in result_container:
            return {"error": result_container["error"]}
        if "data" not in result_container:
            return {"error": "Command timed out after 30 s"}
        return {"result": result_container["data"]}


# Singleton server instance
_server: BlenderMCPServer = None


# ──────────────────────────────────────────────
# Operators
# ──────────────────────────────────────────────

class MCP_OT_StartServer(bpy.types.Operator):
    bl_idname = "mcp.start_server"
    bl_label = "Start MCP Server"
    bl_description = "Start the Blender MCP socket server"

    def execute(self, context):
        global _server
        props = context.scene.mcp_props
        _server = BlenderMCPServer(host="localhost", port=props.port)
        try:
            _server.start()
            props.running = True
            self.report({"INFO"}, f"MCP Server started on port {props.port}")
        except Exception as e:
            self.report({"ERROR"}, str(e))
        return {"FINISHED"}


class MCP_OT_StopServer(bpy.types.Operator):
    bl_idname = "mcp.stop_server"
    bl_label = "Stop MCP Server"
    bl_description = "Stop the Blender MCP socket server"

    def execute(self, context):
        global _server
        if _server:
            _server.stop()
            _server = None
        context.scene.mcp_props.running = False
        self.report({"INFO"}, "MCP Server stopped")
        return {"FINISHED"}


# ──────────────────────────────────────────────
# Properties and Panel
# ──────────────────────────────────────────────

class MCPProperties(bpy.types.PropertyGroup):
    port: IntProperty(name="Port", default=9876, min=1024, max=65535)
    running: BoolProperty(name="Running", default=False)


class MCP_PT_Panel(bpy.types.Panel):
    bl_label = "Blender MCP Server"
    bl_idname = "MCP_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "MCP"

    def draw(self, context):
        layout = self.layout
        props = context.scene.mcp_props

        box = layout.box()
        row = box.row()
        row.label(text="Status:", icon="RADIOBUT_ON" if props.running else "RADIOBUT_OFF")
        row.label(text="Running" if props.running else "Stopped")

        box.prop(props, "port")

        row = layout.row(align=True)
        if not props.running:
            row.operator("mcp.start_server", icon="PLAY")
        else:
            row.operator("mcp.stop_server", icon="SNAP_FACE")

        layout.separator()
        layout.label(text="Available Commands:", icon="INFO")
        for cmd in sorted(HANDLERS):
            layout.label(text=f"  {cmd}", icon="DOT")


# ──────────────────────────────────────────────
# Registration
# ──────────────────────────────────────────────

CLASSES = [
    MCPProperties,
    MCP_OT_StartServer,
    MCP_OT_StopServer,
    MCP_PT_Panel,
]


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mcp_props = bpy.props.PointerProperty(type=MCPProperties)
    print("[BlenderMCP] Addon registered. Open the MCP panel in the 3D Viewport sidebar (N).")


def unregister():
    global _server
    if _server:
        _server.stop()
        _server = None
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.mcp_props


if __name__ == "__main__":
    register()
