"""Request the existing local editor recorder without sending it VNC credentials."""

import os
from pathlib import Path
import secrets
import stat
import time

from sandbox_runtime import write_json


def request_editor_recorder(workspace: Path, sandbox_id: str):
    locks = workspace.parent.parent / "locks"
    if (workspace.name != sandbox_id or workspace.parent.name != "sandboxes"
            or locks.resolve() != locks):
        raise ValueError("This desktop is not linked to the local editor recorder.")
    info = locks.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("The editor request directory is not private.")
    request = locks / f"editor-view-{secrets.token_hex(16)}.json"
    write_json(request, {"sandbox_id": sandbox_id, "expires": int(time.time() * 1000) + 30000})
    try:
        for _ in range(40):
            if not request.exists():
                return {"status": "requested", "viewer": "editor_recorder"}
            time.sleep(0.25)
        raise RuntimeError("Open the RPA Sandbox extension in the local editor and configure this private sandbox directory.")
    finally:
        request.unlink(missing_ok=True)
