#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use anyhow::Result;
use eframe::egui::{self, Color32, RichText};
use mcp_clients::{all_clients, register_client, unregister_client};
use mcp_core::{serve_stdio, ServerMode, ToolBackend, ToolDef, ToolResult};
use mcp_ui::{run_manager, EngineMeta, EnginePanel, LogBuffer};
use serde_json::{json, Value};
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{SocketAddr, TcpStream};
use std::path::PathBuf;
use std::process::Command;
use std::time::Duration;

const BLENDER_ADDR: &str = "127.0.0.1:9876";
const SERVER_NAME: &str = "blender";
const ADDON_PAYLOAD: &str = include_str!("../assets/blender_addon.py");
const STARTUP_PAYLOAD: &str = r#"import bpy
def _auto_start_mcp():
    try:
        bpy.ops.preferences.addon_enable(module="blender_addon")
    except Exception:
        pass
    try:
        if hasattr(bpy.ops, "mcp") and hasattr(bpy.ops.mcp, "start_server"):
            bpy.ops.mcp.start_server()
    except Exception:
        pass
bpy.app.timers.register(_auto_start_mcp, first_interval=1.5)
"#;

fn blender_tools() -> Vec<ToolDef> {
    vec![
        ToolDef::new("blender_get_scene_info", "Return a full summary of the current Blender scene.", json!({"type":"object","properties":{},"required":[]})),
        ToolDef::new("blender_get_object_info", "Return detailed info about a specific Blender object.", json!({"type":"object","properties":{"name":{"type":"string"}},"required":["name"]})),
        ToolDef::new("blender_execute_python", "Execute arbitrary Python code inside Blender using bpy. Set 'result' to return data.", json!({"type":"object","properties":{"code":{"type":"string"}},"required":["code"]})),
        ToolDef::new("blender_create_object", "Create a new object in Blender (CUBE, SPHERE, CYLINDER, CONE, TORUS, PLANE, CIRCLE, MONKEY, EMPTY, CAMERA, LIGHT, ARMATURE, TEXT, CURVE).", json!({"type":"object","properties":{"obj_type":{"type":"string"},"name":{"type":"string"},"location":{"type":"array","items":{"type":"number"}}},"required":["obj_type"]})),
        ToolDef::new("blender_delete_object", "Delete an object from the Blender scene by name.", json!({"type":"object","properties":{"name":{"type":"string"}},"required":["name"]})),
        ToolDef::new("blender_transform_object", "Move, rotate (radians), or scale a Blender object.", json!({"type":"object","properties":{"name":{"type":"string"},"location":{"type":"array","items":{"type":"number"}},"rotation":{"type":"array","items":{"type":"number"}},"scale":{"type":"array","items":{"type":"number"}}},"required":["name"]})),
        ToolDef::new("blender_set_material", "Apply a Principled BSDF material with RGBA color [0..1] to an object.", json!({"type":"object","properties":{"obj_name":{"type":"string"},"color":{"type":"array","items":{"type":"number"}},"material_name":{"type":"string"}},"required":["obj_name","color"]})),
        ToolDef::new("blender_render", "Trigger a render in Blender, optionally saving to filepath.", json!({"type":"object","properties":{"filepath":{"type":"string"},"resolution_x":{"type":"integer"},"resolution_y":{"type":"integer"}},"required":[]})),
        ToolDef::new("blender_save_file", "Save the current .blend file.", json!({"type":"object","properties":{"filepath":{"type":"string"}},"required":[]})),
        ToolDef::new("blender_list_collections", "List all collections and their member objects.", json!({"type":"object","properties":{},"required":[]})),
        ToolDef::new("blender_set_keyframe", "Insert a keyframe on an object for data_path at frame.", json!({"type":"object","properties":{"obj_name":{"type":"string"},"frame":{"type":"integer"},"data_path":{"type":"string"},"index":{"type":"integer"}},"required":["obj_name","frame"]})),
        ToolDef::new("blender_select_object", "Select an object and make it active.", json!({"type":"object","properties":{"name":{"type":"string"},"deselect_others":{"type":"boolean"}},"required":["name"]})),
        ToolDef::new("blender_join_objects", "Join multiple mesh objects into one.", json!({"type":"object","properties":{"names":{"type":"array","items":{"type":"string"}},"target_name":{"type":"string"}},"required":["names"]})),
        ToolDef::new("blender_set_frame", "Set the active timeline frame.", json!({"type":"object","properties":{"frame":{"type":"integer"}},"required":["frame"]})),
        ToolDef::new("blender_apply_modifier", "Add/configure a modifier (SUBSURF, MIRROR, SOLIDIFY, BOOLEAN, ARRAY, BEVEL, DECIMATE, REMESH, SKIN, WELD).", json!({"type":"object","properties":{"obj_name":{"type":"string"},"modifier_type":{"type":"string"}},"required":["obj_name","modifier_type"]})),
        ToolDef::new("blender_get_viewport_screenshot", "Capture a live screenshot of the active Blender 3D Viewport.", json!({"type":"object","properties":{"filepath":{"type":"string"},"max_size":{"type":"integer"}},"required":[]})),
        ToolDef::new("blender_get_polyhaven_categories", "List Poly Haven asset categories (hdris, textures, models).", json!({"type":"object","properties":{"asset_type":{"type":"string"}},"required":[]})),
        ToolDef::new("blender_search_polyhaven_assets", "Search Poly Haven HDRIs, PBR textures, or 3D models.", json!({"type":"object","properties":{"asset_type":{"type":"string"},"categories":{"type":"string"},"query":{"type":"string"}},"required":[]})),
        ToolDef::new("blender_download_polyhaven_asset", "Download and import a Poly Haven asset into Blender.", json!({"type":"object","properties":{"asset_id":{"type":"string"},"asset_type":{"type":"string"},"resolution":{"type":"string"},"file_format":{"type":"string"}},"required":["asset_id","asset_type"]})),
        ToolDef::new("blender_set_texture", "Apply a Poly Haven texture (by asset_id) to a Blender object.", json!({"type":"object","properties":{"object_name":{"type":"string"},"texture_id":{"type":"string"}},"required":["object_name","texture_id"]})),
    ]
}

fn map_command(tool: &str) -> Option<&'static str> {
    Some(match tool {
        "blender_get_scene_info" | "get_scene_info" => "get_scene_info",
        "blender_get_object_info" | "get_object_info" => "get_object_info",
        "blender_execute_python" | "execute_blender_code" => "execute_python",
        "blender_create_object" => "create_object",
        "blender_delete_object" => "delete_object",
        "blender_transform_object" => "transform_object",
        "blender_set_material" => "set_material",
        "blender_render" => "render",
        "blender_save_file" => "save_file",
        "blender_list_collections" => "list_collections",
        "blender_set_keyframe" => "set_keyframe",
        "blender_select_object" => "select_object",
        "blender_join_objects" => "join_objects",
        "blender_set_frame" => "set_frame",
        "blender_apply_modifier" => "apply_modifier",
        "blender_get_viewport_screenshot" | "get_viewport_screenshot" => "get_viewport_screenshot",
        "blender_get_polyhaven_categories" | "get_polyhaven_categories" => "get_polyhaven_categories",
        "blender_search_polyhaven_assets" | "search_polyhaven_assets" => "search_polyhaven_assets",
        "blender_download_polyhaven_asset" | "download_polyhaven_asset" => "download_polyhaven_asset",
        "blender_set_texture" | "set_texture" => "set_texture",
        _ => return None,
    })
}

struct BlenderBackend {
    stream: Option<TcpStream>,
}

impl BlenderBackend {
    fn new() -> Self {
        Self { stream: None }
    }

    fn send_command(&mut self, command: &str, params: Value) -> Result<Value> {
        if self.stream.is_none() {
            let addr: SocketAddr = BLENDER_ADDR.parse()?;
            let s = TcpStream::connect_timeout(&addr, Duration::from_secs(5))?;
            s.set_read_timeout(Some(Duration::from_secs(30)))?;
            s.set_write_timeout(Some(Duration::from_secs(10)))?;
            self.stream = Some(s);
        }
        let s = self.stream.as_mut().unwrap();
        let payload = serde_json::to_string(&json!({ "command": command, "params": params }))?;
        if writeln!(s, "{payload}").is_err() || s.flush().is_err() {
            self.stream = None;
            anyhow::bail!("Lost connection to Blender on {BLENDER_ADDR}");
        }
        let mut reader = BufReader::new(s.try_clone()?);
        let mut line = String::new();
        let n = reader.read_line(&mut line)?;
        if n == 0 {
            self.stream = None;
            anyhow::bail!("Blender closed the TCP connection");
        }
        Ok(serde_json::from_str(line.trim())?)
    }
}

impl ToolBackend for BlenderBackend {
    fn list_tools(&mut self) -> Vec<ToolDef> {
        blender_tools()
    }

    fn call_tool(&mut self, name: &str, args: Value) -> ToolResult {
        let Some(cmd) = map_command(name) else {
            return ToolResult::error(format!("Unknown Blender tool '{name}'"));
        };
        match self.send_command(cmd, args) {
            Ok(resp) => {
                if let Some(err) = resp.get("error") {
                    return ToolResult::error(format!("Blender error:\n{err}"));
                }
                let mut res = resp.get("result").cloned().unwrap_or(resp);
                if let Some(obj) = res.as_object_mut() {
                    if let Some(b64) = obj.remove("base64_png").and_then(|v| v.as_str().map(str::to_string)) {
                        return ToolResult {
                            content: vec![
                                json!({ "type": "text", "text": serde_json::to_string_pretty(&res).unwrap_or_default() }),
                                json!({ "type": "image", "data": b64, "mimeType": "image/png" }),
                            ],
                            is_error: false,
                        };
                    }
                }
                ToolResult::json_pretty(&res)
            }
            Err(e) => {
                self.stream = None;
                ToolResult::error(format!("Cannot connect to Blender ({BLENDER_ADDR}): {e}"))
            }
        }
    }
}

fn find_blender_exe() -> Option<PathBuf> {
    let base = PathBuf::from(r"C:\Program Files\Blender Foundation");
    let entries = fs::read_dir(base).ok()?;
    let mut dirs: Vec<PathBuf> = entries
        .filter_map(Result::ok)
        .map(|e| e.path())
        .filter(|p| p.is_dir())
        .collect();
    dirs.sort();
    dirs.reverse();
    for d in dirs {
        let exe = d.join("blender.exe");
        if exe.exists() {
            return Some(exe);
        }
    }
    None
}

fn install_addon_into_all_versions() -> Vec<String> {
    let mut installed = Vec::new();
    let Some(appdata) = dirs::config_dir() else {
        return installed;
    };
    let root = appdata.join("Blender Foundation").join("Blender");
    let Ok(entries) = fs::read_dir(&root) else {
        return installed;
    };
    for entry in entries.filter_map(Result::ok) {
        let ver_dir = entry.path();
        if !ver_dir.is_dir() {
            continue;
        }
        let addons = ver_dir.join("scripts").join("addons");
        let startup = ver_dir.join("scripts").join("startup");
        if fs::create_dir_all(&addons).is_ok() && fs::create_dir_all(&startup).is_ok() {
            let a_ok = fs::write(addons.join("blender_addon.py"), ADDON_PAYLOAD).is_ok();
            let s_ok = fs::write(startup.join("blender_mcp_startup.py"), STARTUP_PAYLOAD).is_ok();
            if a_ok && s_ok {
                installed.push(ver_dir.file_name().unwrap_or_default().to_string_lossy().to_string());
            }
        }
    }
    installed
}

fn probe_socket() -> bool {
    let Ok(addr) = BLENDER_ADDR.parse::<SocketAddr>() else {
        return false;
    };
    TcpStream::connect_timeout(&addr, Duration::from_millis(180)).is_ok()
}

struct BlenderPanel {
    blender_exe: Option<PathBuf>,
    last_probe: std::time::Instant,
    online: bool,
}

impl BlenderPanel {
    fn new() -> Self {
        Self {
            blender_exe: find_blender_exe(),
            last_probe: std::time::Instant::now() - Duration::from_secs(10),
            online: false,
        }
    }
}

impl EnginePanel for BlenderPanel {
    fn meta(&self) -> EngineMeta {
        EngineMeta {
            title: "Blender MCP Manager",
            subtitle: "Universal Rust Bridge · Standard MCP + Rhai Code Mode · TCP localhost:9876",
            server_name: SERVER_NAME,
            version: env!("CARGO_PKG_VERSION"),
            accent: Color32::from_rgb(245, 158, 11),
            default_mode: ServerMode::Hybrid,
        }
    }

    fn status_badge(&mut self) -> (String, bool) {
        if self.last_probe.elapsed().as_secs() >= 2 {
            self.last_probe = std::time::Instant::now();
            self.online = probe_socket();
        }
        if self.online {
            ("BLENDER ONLINE (9876)".to_string(), true)
        } else {
            ("BLENDER OFFLINE".to_string(), false)
        }
    }

    fn on_before_activate(&mut self, logs: &mut LogBuffer) {
        let vers = install_addon_into_all_versions();
        if vers.is_empty() {
            logs.warn("No Blender config folder found in %APPDATA%\\Blender Foundation\\Blender");
        } else {
            logs.ok(format!("Installed embedded addon + startup hook for Blender {}", vers.join(", ")));
        }
    }

    fn render_engine_controls(&mut self, ui: &mut egui::Ui, logs: &mut LogBuffer) {
        let exe_text = self
            .blender_exe
            .as_ref()
            .map(|p| p.to_string_lossy().to_string())
            .unwrap_or_else(|| "Not auto-detected".to_string());
        ui.label(RichText::new(format!("Blender Binary: {exe_text}")).size(12.5));
        ui.add_space(6.0);
        ui.horizontal(|ui| {
            if ui.button("Install Addon + Startup Hook").clicked() {
                self.on_before_activate(logs);
            }
            if ui.button("Launch Blender").clicked() {
                if let Some(ref exe) = self.blender_exe {
                    match Command::new(exe).spawn() {
                        Ok(_) => logs.ok("Launched Blender"),
                        Err(e) => logs.err(format!("Failed to launch Blender: {e}")),
                    }
                } else {
                    logs.warn("Blender executable not detected");
                }
            }
            if ui.button("Test Socket (9876)").clicked() {
                self.online = probe_socket();
                if self.online {
                    logs.ok("TCP socket localhost:9876 is ONLINE");
                } else {
                    logs.warn("TCP socket localhost:9876 is offline — start Blender first");
                }
            }
        });
    }
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().collect();

    if let Some(mode) = ServerMode::from_args(&args) {
        return serve_stdio("blender-mcp", env!("CARGO_PKG_VERSION"), mode, BlenderBackend::new());
    }
    if args.iter().any(|a| a == "--activate") {
        let vers = install_addon_into_all_versions();
        eprintln!("[blender-mcp] Installed addon for versions: {:?}", vers);
        let exe = std::env::current_exe()?;
        for c in all_clients() {
            if c.config_path.as_ref().is_some_and(|p| p.exists() || p.parent().is_some_and(|par| par.exists())) {
                let _ = register_client(&c, SERVER_NAME, &exe, ServerMode::Hybrid, &[]);
                eprintln!("[blender-mcp] Registered {}", c.display_name);
            }
        }
        return Ok(());
    }
    if args.iter().any(|a| a == "--deactivate") {
        for c in all_clients() {
            let _ = unregister_client(&c, SERVER_NAME);
        }
        return Ok(());
    }

    run_manager(BlenderPanel::new()).map_err(|e| anyhow::anyhow!("{e}"))
}
