"""Desktop settings and runtime environment shared by the Welcome window and MCP."""
import json
from hashlib import sha256
import os
from pathlib import Path
import secrets
import stat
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
    registered = profile.setdefault("workspaces", [])
    if str(workspace) not in registered:
        registered.append(str(workspace))
    profile.setdefault("token", secrets.token_hex(32))
    write(PROFILE, profile)
    return profile


def environment_workspace(workspace):
    """Resolve explicit environment reuse while rejecting malformed cycles."""
    current = Path(workspace).resolve()
    seen = set()
    while True:
        if current in seen:
            raise ValueError("Shared environment settings contain a workspace cycle.")
        seen.add(current)
        source = read(current / "config/desktop.json", {}).get("environment_workspace")
        if not source:
            return current
        candidate = Path(source)
        if not candidate.is_absolute():
            raise ValueError("The shared environment workspace must be an absolute path.")
        current = candidate.resolve()


def python(workspace):
    return environment_workspace(workspace) / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def environment_ready(workspace):
    owner = environment_workspace(workspace)
    return python(owner).is_file() and (owner / ".venv/.rpa-ready.json").is_file()


def environment(workspace, config):
    owner = environment_workspace(workspace)
    models = owner / ".venv" / "models"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", RPA_DESKTOP_UI_LANGUAGE="en", RPA_DESKTOP_ICON=str(HERE / "icon.png"),
               PADDLE_PDX_CACHE_HOME=str(models / "paddlex"),
               PADDLE_HOME=str(models / "paddle"), HF_HOME=str(models / "huggingface"),
               RPA_VISION_CACHE=str(models / "vision"), XDG_CONFIG_HOME=str(workspace / "config"),
               RPA_WORKSPACE=str(workspace), RPA_RECORDINGS_DIR=config["recordings"], RPA_VNC_HOST=config["host"],
               RPA_VNC_PORT=str(config["vnc_port"]))
    venv = owner / ".venv"
    env.update(VIRTUAL_ENV=str(venv), PATH=str(python(workspace).parent) + os.pathsep + env.get("PATH", ""),
               RPA_SHARED_OCR="1", RPA_OCR_PYTHON=str(python(workspace)))
    return env


def mcp_mode(profile):
    """Never infer access to a personal workspace on macOS or Linux."""
    mode = profile.get("mcp_mode", "isolated" if os.name == "posix" else "workspace")
    if mode not in {"workspace", "isolated"}:
        raise ValueError("Choose private agent or personal workspace access in MCP Server.")
    if mode == "isolated" and os.name != "posix":
        raise ValueError("Private agent sandboxes require macOS or Linux.")
    return mode


def isolated_root():
    """Keep sandbox ownership independent of the active personal workspace."""
    if os.name != "posix":
        raise ValueError("Private agent sandboxes require macOS or Linux.")
    root = PROFILE.expanduser().resolve().parent / "agent-sandboxes"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("The private agent sandboxes directory must belong to you and use permissions 0700.")
    return root


def isolated_engine(label):
    try:
        return {"Docker Desktop": "docker", "Podman Desktop": "podman"}[label]
    except KeyError as exc:
        raise ValueError("Choose Docker Desktop or Podman Desktop for private agent sandboxes.") from exc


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


def workspace_catalog(profile=None):
    profile = profile or read(PROFILE, {})
    paths = profile.get("workspaces") or ([profile["workspace"]] if profile.get("workspace") else [])
    entries = []
    for raw in paths:
        workspace = Path(raw).resolve()
        config = settings(workspace)
        values = {"RPA_VNC_HOST": config["host"], "RPA_VNC_PORT": str(config["vnc_port"])}
        if str(workspace) == os.environ.get("RPA_WORKSPACE") and os.environ.get("RPA_SESSION_VNC_PASSWORD"):
            values["RPA_SESSION_VNC_PASSWORD"] = os.environ["RPA_SESSION_VNC_PASSWORD"]
        entries.append({"path": str(workspace), "recordings": config["recordings"],
                        "python": str(python(workspace)), "env": values})
    return entries


def workspace_identifier(workspace):
    """Match the MCP broker's stable workspace ID without starting a worker."""
    return sha256(os.fsencode(Path(workspace).resolve())).hexdigest()[:16]


def desktop_entries(profile=None):
    """Return non-secret desktop metadata for the registered workspace picker."""
    entries = []
    for index, item in enumerate(workspace_catalog(profile), 1):
        workspace = Path(item["path"])
        config = settings(workspace)
        sandbox = read(workspace / "config/sandbox.json", {})
        managed = bool(sandbox) and (sandbox.get("host"), sandbox.get("port")) == (config["host"], config["vnc_port"])
        entries.append({"id": workspace_identifier(workspace), "number": index,
                        "path": str(workspace), "recordings": config["recordings"],
                        "name": workspace.name, "host": config["host"], "port": int(config["vnc_port"]),
                        "type": "managed" if managed else "external",
                        "state": "Stopped" if managed and sandbox.get("status") == "stopped" else "Checking"})
    return entries
