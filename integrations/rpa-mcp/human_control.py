"""Per-workspace operator priority for MCP desktop input and replay."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from secrets import token_hex

from sandbox_runtime import write_json
from shared_worker import locked

EXIT = 75
MESSAGE = ("A person has taken control of this sandbox. Stop sending input and wait for explicit "
           "release. Inspect the current state before deciding how to continue.")
MUTATING = {
    "rpa_record_start", "rpa_record_input", "rpa_record_credential", "rpa_record_save_region",
    "rpa_run_pipeline", "rpa_replay_workflow", "rpa_sandbox_start", "rpa_sandbox_stop", "rpa_sandbox_remove",
}
SCREEN = {"rpa_read_screen", "rpa_record_screen", "rpa_record_preview_region"}
SHORT_INPUT = {"rpa_record_start", "rpa_record_input", "rpa_record_credential", "rpa_record_save_region"}


class HumanControl(RuntimeError):
    pass


def _config(root):
    root = Path(root)
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid sandbox workspace.")
    config = root / "config"
    config.mkdir(mode=0o700, exist_ok=True)
    if config.is_symlink() or not config.is_dir():
        raise ValueError("Invalid sandbox control folder.")
    return config


def _read(config):
    path = config / "operator-control.json"
    if not path.exists():
        return {"active": False, "revision": "initial"}
    if path.is_symlink():
        raise ValueError("Invalid operator-control file.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if type(data.get("active")) is not bool or not isinstance(data.get("revision"), str):
        raise ValueError("Invalid operator control state.")
    return data


def status(root):
    data = _read(_config(root))
    return {"human_control": data["active"], "control_owner": "human" if data["active"] else "agent"}


def set_owner(root, human):
    config = _config(root)
    with locked(config / "operator-input.lock"):
        existing = _read(config)
        if existing["active"] != human:
            write_json(config / "operator-control.json", {"active": human, "revision": token_hex(16)})
    return status(root)


def epoch(root):
    state = _read(_config(root))
    if state["active"]:
        raise HumanControl(MESSAGE)
    return state["revision"]


@contextmanager
def input_guard(root, expected=None):
    if not root:
        yield
        return
    config = _config(root)
    with locked(config / "operator-input.lock"):
        state = _read(config)
        if state["active"] or (expected is not None and expected != state["revision"]):
            raise HumanControl(MESSAGE)
        yield


def workspace():
    if os.environ.get("RPA_ISOLATED_WORKER") == "1":
        return os.environ.get("RPA_WORKSPACE")
    return None


def result():
    return {"status": "human_control", "control_owner": "human", "error": MESSAGE,
            "automatic_resume": False}
