"""Desktop settings and runtime environment shared by the Welcome window and MCP."""
import json
import os
from pathlib import Path
import secrets
import sys
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
SERVER = HERE / "server"
PROFILE = Path(os.environ.get("RPA_DESKTOP_PROFILE", Path.home() / ".rpa-sandbox" / "desktop.json"))


def read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(data, stream, indent=2, ensure_ascii=False)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def settings(workspace):
    workspace = Path(workspace)
    return {"recordings": str(workspace / "recordings"), "port": 8765, "host": "127.0.0.1",
            "vnc_port": 5900, **read(workspace / "config" / "desktop.json", {})}


def select(workspace):
    workspace.mkdir(parents=True, exist_ok=True)
    profile = read(PROFILE, {})
    profile.update(workspace=str(workspace))
    profile.setdefault("token", secrets.token_hex(32))
    write(PROFILE, profile)
    return profile


def python(workspace):
    return workspace / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def environment(workspace, config):
    models = workspace / ".venv" / "models"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", RPA_DESKTOP_UI_LANGUAGE="en", RPA_DESKTOP_ICON=str(HERE / "icon.png"),
               PADDLE_PDX_CACHE_HOME=str(models / "paddlex"),
               PADDLE_HOME=str(models / "paddle"), HF_HOME=str(models / "huggingface"),
               RPA_VISION_CACHE=str(models / "vision"), XDG_CONFIG_HOME=str(workspace / "config"),
               RPA_WORKSPACE=str(workspace), RPA_RECORDINGS_DIR=config["recordings"], RPA_VNC_HOST=config["host"],
               RPA_VNC_PORT=str(config["vnc_port"]))
    venv = workspace / ".venv"
    env.update(VIRTUAL_ENV=str(venv), PATH=str(python(workspace).parent) + os.pathsep + env.get("PATH", ""))
    return env


def launcher_command():
    launcher = os.environ.get("RPA_DESKTOP_LAUNCHER")
    if launcher:
        return [launcher]
    interpreter = Path(sys.executable)
    if os.name == "nt" and interpreter.name.lower() == "pythonw.exe":
        interpreter = interpreter.with_name("python.exe")
    return [str(interpreter), str(HERE / "welcome.py")]



def prepare_windows_venv(workspace, report):
    if str(SERVER) not in sys.path:
        sys.path.insert(0, str(SERVER))
    from python_environment import prepare_windows_venv as prepare
    return prepare(workspace, report)
