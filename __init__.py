import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty
from bpy.types import Operator, Panel, PropertyGroup


API_DIR_NAME = "Render Queue"
API_STATUS_FILE = "api-status.json"
API_TOKEN_FILE = "api-token.json"
API_TIMEOUT_SECONDS = 12


def app_data_dir():
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / API_DIR_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / API_DIR_NAME
    xdg_data_home = os.environ.get("XDG_DATA_HOME")
    if xdg_data_home:
        return Path(xdg_data_home) / API_DIR_NAME
    return Path.home() / ".local" / "share" / API_DIR_NAME


def install_roots():
    if sys.platform == "darwin":
        return [Path.home() / "Applications", Path("/Applications")]
    if os.name != "nt":
        return []
    user_profile = os.environ.get("USERPROFILE")
    if not user_profile:
        return []
    return [Path(user_profile) / ".render-queue" / "apps"]


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def api_status_path():
    return app_data_dir() / API_STATUS_FILE


def api_token_path():
    return app_data_dir() / API_TOKEN_FILE


def read_api_status():
    status = read_json(api_status_path())
    if not isinstance(status, dict):
        return None
    host = status.get("host")
    port = status.get("port")
    if not host or not port:
        return None
    return status


def read_api_token():
    token = read_json(api_token_path())
    if not isinstance(token, dict):
        return None
    value = token.get("token")
    return value if isinstance(value, str) and value.strip() else None


def api_url(path):
    status = read_api_status()
    if not status:
        return None
    return f"http://{status['host']}:{status['port']}{path}"


def api_request(path, payload=None, require_token=False):
    url = api_url(path)
    if not url:
        raise RuntimeError("Render Queue API is not available.")

    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if require_token:
        token = read_api_token()
        if not token:
            raise RuntimeError("Render Queue API token was not found.")
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if payload is not None else "GET")
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            message = json.loads(body).get("error", body)
        except json.JSONDecodeError:
            message = body
        raise RuntimeError(message or f"HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(str(error.reason)) from error


def api_is_ready():
    try:
        api_request("/v1/status")
        return True
    except RuntimeError:
        return False


def api_status():
    try:
        return api_request("/v1/status")
    except RuntimeError:
        return None


def edition_executable(edition):
    if sys.platform == "darwin":
        app_name = f"Render Queue {edition.capitalize()}.app"
        for root in install_roots():
            app_path = root / app_name
            if app_path.exists():
                return app_path
        return None

    for root in install_roots():
        current = root / edition / "current"
        if not current.exists():
            continue

        expected = [
            current / f"Render Queue {edition.capitalize()}.exe",
            current / "Render Queue.exe",
        ]
        for path in expected:
            if path.exists():
                return path

        matches = list(current.glob("*.exe"))
        if matches:
            return matches[0]
    return None


def launch_application(path):
    if sys.platform == "darwin" and path.suffix == ".app":
        subprocess.Popen(["open", "-n", str(path)])
        return
    subprocess.Popen([str(path)], cwd=str(path.parent))


def launch_preferred_app():
    for edition in ("pro", "free"):
        executable = edition_executable(edition)
        if executable:
            launch_application(executable)
            return executable
    return None


def ensure_api_available():
    status = api_status()
    pro_executable = edition_executable("pro")
    if status and (status.get("edition") == "pro" or not pro_executable):
        return

    launched = pro_executable
    if launched:
        launch_application(launched)
    else:
        launched = launch_preferred_app()
    if not launched:
        raise RuntimeError("Render Queue Free or Pro was not found in the expected install location.")

    deadline = time.time() + API_TIMEOUT_SECONDS
    while time.time() < deadline:
        status = api_status()
        if status and (status.get("edition") == "pro" or not pro_executable):
            return
        time.sleep(0.35)

    raise RuntimeError(
        "Render Queue opened, but its local API did not become available. "
        "Install or run a Render Queue build that includes the local API."
    )


def current_blend_path():
    blend_path = bpy.data.filepath
    if not blend_path:
        raise RuntimeError("Save the Blender project before sending it to Render Queue.")
    return blend_path


def build_queue_payload(settings):
    payload = {
        "blendPath": current_blend_path(),
        "mode": settings.send_mode,
    }

    if settings.scene_mode != "savedActiveScene":
        payload["sceneMode"] = settings.scene_mode
    if settings.camera_mode != "sceneActiveCamera":
        payload["cameraMode"] = settings.camera_mode

    if settings.scene_mode == "selectedScenes":
        payload["selectedScenes"] = [bpy.context.scene.name]
    if settings.camera_mode == "selectedCameras" and bpy.context.scene.camera:
        payload["selectedCameras"] = {bpy.context.scene.name: [bpy.context.scene.camera.name]}

    return payload


class RenderQueueSettings(PropertyGroup):
    send_mode: EnumProperty(
        name="Send Mode",
        items=[
            ("enqueueOnly", "Queue Only", "Add the current project to Render Queue"),
            ("enqueueAndStart", "Queue and Start", "Add the project and start rendering"),
        ],
        default="enqueueOnly",
    )
    scene_mode: EnumProperty(
        name="Scenes",
        items=[
            ("savedActiveScene", "Saved Active", "Use the saved active scene"),
            ("selectedScenes", "Current Scene", "Use the current scene"),
            ("allScenes", "All Scenes", "Use all scenes in Render Queue Pro"),
        ],
        default="savedActiveScene",
    )
    camera_mode: EnumProperty(
        name="Cameras",
        items=[
            ("sceneActiveCamera", "Active Camera", "Use each scene active camera"),
            ("selectedCameras", "Current Camera", "Use the current scene camera"),
            ("allCameras", "All Cameras", "Use all cameras in Render Queue Pro"),
        ],
        default="sceneActiveCamera",
    )
    focus_after_send: BoolProperty(
        name="Focus Render Queue",
        default=True,
    )


class RENDERQUEUE_OT_send_to_queue(Operator):
    bl_idname = "render_queue.send_to_queue"
    bl_label = "Send to Render Queue"
    bl_description = "Send the current .blend file to Render Queue"

    def execute(self, context):
        settings = context.scene.render_queue_settings
        try:
            if not bpy.data.filepath:
                bpy.ops.wm.save_as_mainfile("INVOKE_DEFAULT")
                self.report({"WARNING"}, "Save the .blend file, then click Send to Render Queue again.")
                return {"CANCELLED"}
            ensure_api_available()
            payload = build_queue_payload(settings)
            response = api_request("/v1/queue/blend", payload=payload, require_token=True)
            if settings.focus_after_send:
                try:
                    api_request("/v1/app/focus", payload={}, require_token=True)
                except RuntimeError:
                    pass
            added = len(response.get("addedProjects", []))
            self.report({"INFO"}, f"Sent to Render Queue: {added} queue item(s).")
            return {"FINISHED"}
        except RuntimeError as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}


class RENDERQUEUE_OT_check_status(Operator):
    bl_idname = "render_queue.check_status"
    bl_label = "Check Render Queue"
    bl_description = "Check the local Render Queue API"

    def execute(self, _context):
        try:
            ensure_api_available()
            status = api_request("/v1/status")
            edition = status.get("edition", "unknown")
            queue_length = status.get("queueLength", 0)
            self.report({"INFO"}, f"Render Queue {edition}: {queue_length} item(s) queued.")
            return {"FINISHED"}
        except RuntimeError as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}


class RENDERQUEUE_PT_render_panel(Panel):
    bl_label = "Easy Render Queue"
    bl_idname = "RENDERQUEUE_PT_render_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Easy Render Queue"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.render_queue_settings

        if not bpy.data.filepath:
            box = layout.box()
            box.alert = True
            box.label(text="Save this .blend before sending.", icon="ERROR")

        layout.prop(settings, "send_mode")
        layout.prop(settings, "scene_mode")
        layout.prop(settings, "camera_mode")
        layout.prop(settings, "focus_after_send")

        row = layout.row(align=True)
        row.operator("render_queue.send_to_queue", icon="RENDER_ANIMATION")
        row.operator("render_queue.check_status", text="", icon="FILE_REFRESH")


classes = (
    RenderQueueSettings,
    RENDERQUEUE_OT_send_to_queue,
    RENDERQUEUE_OT_check_status,
    RENDERQUEUE_PT_render_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.render_queue_settings = bpy.props.PointerProperty(type=RenderQueueSettings)


def unregister():
    if hasattr(bpy.types.Scene, "render_queue_settings"):
        del bpy.types.Scene.render_queue_settings
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
