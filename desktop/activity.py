"""Read-only desktop health checks and bounded, secret-free run summaries."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess
import sys

RUN = re.compile(r"[0-9a-f]{32}\.json")
SANDBOX = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
STATES = {"passed": "Passed", "failed": "Failed", "skipped": "Skipped", "unverified": "Unverified", "human_control": "Human took control"}


def vnc_banner(host, port, timeout=1.0):
    with socket.create_connection((host, int(port)), timeout=timeout) as connection:
        connection.settimeout(timeout)
        banner = b""
        while len(banner) < 12:
            chunk = connection.recv(12 - len(banner))
            if not chunk:
                break
            banner += chunk
        if not re.fullmatch(rb"RFB \d{3}\.\d{3}\n", banner):
            raise ValueError("This address did not return a valid VNC banner.")


def engine_state(engine):
    binary = "docker" if engine == "Docker Desktop" else "podman"
    executable = shutil.which(binary)
    if not executable:
        program_files = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        fallback = ([program_files / "Docker/Docker/resources/bin/docker.exe", program_files / "RedHat/Podman/podman.exe"]
                    if os.name == "nt" else
                    [Path("/Applications/Docker.app/Contents/Resources/bin/docker"), Path("/opt/podman/bin/podman")])
        candidate = fallback[0 if binary == "docker" else 1]
        executable = str(candidate) if candidate.is_file() else None
    if executable is None:
        return "Not installed", f"Install or select a supported engine. {engine} was not found."
    try:
        command = [executable]
        if binary == "docker" and sys.platform == "darwin":
            command += ["--context", "desktop-linux"]
        result = subprocess.run([*command, "info"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=5,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        if result.returncode == 0:
            return "Ready", f"{engine} responded."
    except (OSError, subprocess.TimeoutExpired):
        pass
    return "Not responding", f"Open {engine} and run the check again."


def _private_dir(path):
    try:
        info = path.lstat()
        return path.resolve() == path and stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077
    except OSError:
        return False


def _data(path, private=False):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 128 * 1024:
            return {}
        if private and (info.st_uid != os.getuid() or info.st_nlink != 1 or info.st_mode & 0o077):
            return {}
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or opened.st_size > 128 * 1024 or (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
                return {}
            if private and (opened.st_uid != os.getuid() or opened.st_nlink != 1 or opened.st_mode & 0o077):
                return {}
            value = json.loads(stream.read(128 * 1024 + 1))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def _label(value, default=""):
    if not isinstance(value, str):
        return default
    return "".join(c if c.isprintable() else " " for c in value).strip()[:160] or default


def _rows(recordings, target, scope, private=False):
    directory = recordings / "rpa-runs"
    if (private and not _private_dir(directory)) or (not private and directory.is_symlink()):
        return []
    result = []
    try:
        dates = []
        for path in directory.iterdir():
            if RUN.fullmatch(path.name):
                try:
                    dates.append((path.lstat().st_mtime, path))
                except OSError:
                    continue
    except OSError:
        return []
    for _, path in sorted(dates, reverse=True)[:60]:
        item = _data(path, private)
        if item.get("id") != path.stem or not isinstance(item.get("status"), str) or item["status"] not in STATES:
            continue
        try:
            when = datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00"))
            if when.tzinfo is None:
                continue
            when = when.astimezone(timezone.utc)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            continue
        actor = item.get("actor") if isinstance(item.get("actor"), dict) else {}
        kind = actor.get("kind")
        name = _label(actor.get("name")) if kind == "agent" else ""
        actor_label = {"manual": "Manual", "agent": f"Agent: {name or 'Name not recorded'}"}.get(kind, "Unknown") if isinstance(kind, str) else "Unknown"
        stages = item.get("stages")
        result.append({"time": when, "title": _label(item.get("title"), "Workflow run"), "actor": actor_label,
                       "actor_key": scope if name else "", "kind": kind if kind in ("agent", "manual") else "unknown",
                       "target": target, "state": STATES[item["status"]],
                       "stages": [(_label(stage.get("name"), "Workflow stage"), STATES[stage["status"]])
                                  for stage in (stages[:40] if isinstance(stages, list) else [])
                                  if isinstance(stage, dict) and isinstance(stage.get("status"), str) and stage["status"] in STATES]})
    return result


def history(workspaces, private_root=None):
    rows, seen = [], set()
    # Private history is never read through the less restrictive workspace path.
    private = private_root / "sandboxes" if private_root else None
    if private is not None and _private_dir(private_root) and _private_dir(private):
        try:
            entries = list(private.iterdir())
        except OSError:
            entries = []
        for sandbox in entries:
            if not SANDBOX.fullmatch(sandbox.name) or not _private_dir(sandbox):
                continue
            identity = _data(sandbox / "identity.json", True)
            recordings = sandbox / "recordings"
            if identity.get("sandbox_id") == sandbox.name and _private_dir(recordings):
                rows.extend(_rows(recordings, _label(identity.get("sandbox_name"), "Agent sandbox"), sandbox.name, True))
    for entry in workspaces:
        try:
            recordings = Path(entry["recordings"]).resolve()
            if recordings in seen or (private is not None and recordings.is_relative_to(private)):
                continue
            seen.add(recordings)
            rows.extend(_rows(recordings, Path(entry["path"]).name, str(recordings)))
        except (OSError, RuntimeError, ValueError):
            continue
    return sorted(rows, key=lambda item: item["time"], reverse=True)[:240]
