"""Per-user VNC authentication shared by local RPA Sandbox clients on POSIX."""

from hashlib import sha256
import os
from pathlib import Path
import stat
import sys
from tempfile import NamedTemporaryFile


def password_path(host, port):
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    if os.environ.get("RPA_WORKSPACE"):
        config = Path(os.environ["RPA_WORKSPACE"]) / "config"
    if not config.is_absolute():
        config = Path.home() / ".config"
    directory = config / "rpa-sandbox" / "vnc"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise OSError("RPA Sandbox VNC profile directory must be private to the current user.")
    key = sha256(f"{host.strip().lower()}:{int(port)}".encode()).hexdigest()
    return directory / key


def load_password(host, port):
    if os.name != "posix":
        return None
    path = password_path(host, port)
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "r", encoding="utf-8") as file:
            info = os.fstat(file.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise OSError("RPA Sandbox VNC profile must be private to the current user.")
            return file.read()
    except FileNotFoundError:
        return None


def save_password(host, port, password):
    if os.name != "posix":
        return
    path = password_path(host, port)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(password)
            file.flush()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def configure_environment():
    import json
    workspace = os.environ.get("RPA_WORKSPACE")
    if workspace:
        state_path = Path(workspace) / "config/sandbox.json"
        if state_path.exists():
            state = json.loads(state_path.read_text())
            if state.get("status") == "running":
                os.environ.update(RPA_VNC_HOST=state["host"], RPA_VNC_PORT=str(state["port"]))
                if os.name == "nt":
                    from sandbox_runtime import connection_info
                    password = connection_info(workspace)["password"]
                else:
                    password = load_password(state["host"], state["port"])
                if password is not None:
                    os.environ["VNC_PASSWORD"] = password
                    return
    if "RPA_SESSION_VNC_PASSWORD" in os.environ:
        os.environ["VNC_PASSWORD"] = os.environ["RPA_SESSION_VNC_PASSWORD"]
        return
    host = os.environ.get("RPA_VNC_HOST", "127.0.0.1")
    port = os.environ.get("RPA_VNC_PORT", "5900")
    supplied = os.environ.get("VNC_PASSWORD")
    if supplied:
        save_password(host, port, supplied)
        return
    password = load_password(host, port)
    if password is not None:
        os.environ["VNC_PASSWORD"] = password
    elif "RPA_VNC_PASSWORD_FALLBACK" in os.environ:
        os.environ["VNC_PASSWORD"] = os.environ["RPA_VNC_PASSWORD_FALLBACK"]


if __name__ == "__main__":
    import json

    action, host, port = sys.argv[1:]
    try:
        if action == "save":
            save_password(host, port, json.load(sys.stdin))
        elif action == "read":
            print(json.dumps(load_password(host, port)))
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
