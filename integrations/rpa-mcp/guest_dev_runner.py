"""Opt-in development execution inside one explicitly selected managed sandbox."""
import json
import os
import re
import selectors
import shutil
import stat
import subprocess
import sys
import time
from contextlib import suppress
from hashlib import sha256
from pathlib import Path

from human_control import epoch, input_guard
from sandbox_runtime import GRAPHICS_MODES
from viewer_files import download

SOURCE = "Hello.java"
MAX_SOURCE = 64 * 1024
MAX_OUTPUT = 16 * 1024
INSPECT_TIMEOUT = 5
HOST_TIMEOUT = 34
IDENTIFIER = re.compile(r"[0-9a-f]{64}")
# This script is constant; Java source is only sent as stdin, never as shell code.
# timeout runs inside the guest so killing the host client is not the primary limit.
GUEST_SCRIPT = """set -eu
if [ ! -x /usr/bin/java ]; then
    printf '%s\n' 'Java is not installed in this sandbox. Configure a guest JDK first.' >&2
    exit 127
fi
umask 077
scratch=$(/usr/bin/mktemp -d /tmp/rpa-java.XXXXXXXX)
trap '/usr/bin/rm -rf -- "$scratch"' EXIT
/usr/bin/cat > "$scratch/Hello.java"
cd "$scratch"
/usr/bin/java -Xmx128m "$scratch/Hello.java"
"""


def _state(root):
    path = root / "config" / "sandbox.json"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
            raise ValueError("Invalid managed sandbox state.")
        state = json.loads(stream.read(65537))
    if not isinstance(state, dict) or state.get("status") != "running":
        raise ValueError("Start the managed sandbox before running a development command.")
    return state.get("engine"), state.get("mode")


def _checked_json(argv):
    try:
        reply = subprocess.run(argv, check=True, capture_output=True, text=True, timeout=INSPECT_TIMEOUT)
        return reply.stdout
    except (OSError, subprocess.SubprocessError):
        raise ValueError("Could not inspect the selected sandbox container.") from None


def _container(root, engine, mode):
    if engine not in ("docker", "podman") or mode not in GRAPHICS_MODES:
        raise ValueError("Invalid managed sandbox engine or mode.")
    if sys.platform == "darwin":
        fallback = "/Applications/Docker.app/Contents/Resources/bin/docker" if engine == "docker" else "/opt/podman/bin/podman"
    else:
        fallback = ""
    executable = shutil.which(engine) or (fallback if os.path.isfile(fallback) else None)
    if not executable:
        raise ValueError("The selected container engine is not available.")
    command = [executable]
    if sys.platform == "darwin" and engine == "docker":
        command += ["--context", "desktop-linux"]
    service = "nvidia-cdi" if engine == "podman" and mode == "nvidia" else mode
    project = "rpa-" + sha256(os.fsencode(root)).hexdigest()[:12] + "-" + mode
    labels = {"com.docker.compose.project": project, "com.docker.compose.service": service}
    query = [*command, "ps", "--quiet", "--no-trunc"]
    for key, value in labels.items():
        query += ["--filter", f"label={key}={value}"]
    ids = _checked_json(query).split()
    if len(ids) != 1 or not IDENTIFIER.fullmatch(ids[0]):
        raise ValueError("Expected exactly one running managed sandbox container.")
    cid = ids[0]
    entries = json.loads(_checked_json([*command, "inspect", cid]))
    if not isinstance(entries, list) or len(entries) != 1 or not isinstance(entries[0], dict):
        raise ValueError("Invalid container metadata.")
    item = entries[0]
    config = item.get("Config") or {}
    actual_labels = config.get("Labels") or {}
    host = item.get("HostConfig") or {}
    if ((item.get("Id") or item.get("ID")) != cid or (item.get("State") or {}).get("Running") is not True
            or any(actual_labels.get(key) != value for key, value in labels.items())
            or host.get("Privileged") is not False or host.get("CapAdd")
            or any(host.get(key) == "host" for key in ("PidMode", "IpcMode", "UTSMode", "NetworkMode"))):
        raise ValueError("Container identity or isolation did not match the expected sandbox.")
    home = root / "sandbox" / "volumes" / engine / mode / "home"
    mounts = item.get("Mounts")
    if not isinstance(mounts, list) or not all(isinstance(mount, dict) for mount in mounts):
        raise ValueError("Invalid container mount metadata.")
    # /tmp is an explicit Compose tmpfs; engines do not report it uniformly.
    bindings = [mount for mount in mounts
                if not (mount.get("Type") == "tmpfs" and mount.get("Destination") == "/tmp")]
    if len(bindings) != 1:
        raise ValueError("Unexpected mounts on the managed sandbox; refusing development execution.")
    mount = bindings[0]
    source = mount.get("Source")
    # Docker Desktop may report the VM-side spelling of the same bind mount.
    spellings = {str(home)}
    if sys.platform == "darwin" and engine == "docker":
        spellings |= {"/host_mnt" + str(home), "/run/desktop/mnt/host" + str(home)}
    if (mount.get("Type") != "bind" or mount.get("Destination") != "/home/ubuntu"
            or not isinstance(source, str) or source not in spellings):
        raise ValueError("The managed sandbox home mount did not match the selected sandbox.")
    return command, cid


def _communicate(proc, source):
    """Pump bounded output and only a small fixed input; never leave host CLI waiting."""
    output = bytearray()
    truncated = False
    deadline = time.monotonic() + HOST_TIMEOUT
    with selectors.DefaultSelector() as selector:
        for stream in (proc.stdin, proc.stdout):
            os.set_blocking(stream.fileno(), False)
        if source:
            selector.register(proc.stdin, selectors.EVENT_WRITE)
        else:
            proc.stdin.close()
        selector.register(proc.stdout, selectors.EVENT_READ)
        payload = memoryview(source)
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired("sandbox Java client", HOST_TIMEOUT)
            for key, events in selector.select(timeout=remaining):
                stream = key.fileobj
                if events & selectors.EVENT_WRITE:
                    try:
                        payload = payload[os.write(stream.fileno(), payload):]
                    except BrokenPipeError:
                        payload = payload[len(payload):]
                    if not payload:
                        selector.unregister(stream)
                        stream.close()
                else:
                    data = os.read(stream.fileno(), 8192)
                    if data:
                        capacity = MAX_OUTPUT - len(output)
                        truncated |= len(data) > capacity
                        output.extend(data[:capacity])
                    else:
                        selector.unregister(stream)
                        stream.close()
        proc.wait(timeout=max(0.01, deadline - time.monotonic()))
    return {"exit_code": proc.returncode, "output": output.decode("utf-8", "replace"),
            "output_truncated": truncated, "sandbox_timeout": proc.returncode == 124}


def run_java_source(workspace, *, confirmed, expected_engine=None):
    """Execute exchanged Hello.java as ubuntu, after the caller authorizes this sandbox."""
    if confirmed is not True:
        raise ValueError("Confirm the user authorized this Java source to run in the sandbox.")
    if sys.platform != "darwin" and not sys.platform.startswith("linux"):
        raise ValueError("Guest development execution is supported on Linux and macOS hosts.")
    path = Path(workspace)
    if not path.is_absolute():
        raise ValueError("Select an authorized managed sandbox first.")
    try:
        root = path.resolve(strict=True)
        if root != path or root.is_symlink():
            raise ValueError("Invalid managed sandbox path.")
        revision = epoch(root)
        engine, mode = _state(root)
        if expected_engine is not None and engine != expected_engine:
            raise ValueError("The running sandbox engine did not match the authorized profile.")
        with download(root, SOURCE) as (stream, size):
            if not 0 < size <= MAX_SOURCE:
                raise ValueError("Hello.java must be non-empty and at most 64 KiB.")
            source = stream.read(MAX_SOURCE + 1)
        if len(source) != size:
            raise ValueError("Hello.java changed while it was being read.")
        command, cid = _container(root, engine, mode)
        argv = [*command, "exec", "--interactive", "--user", "ubuntu", "--workdir", "/tmp", cid,
                "/usr/bin/env", "-i", "HOME=/home/ubuntu", "PATH=/usr/bin:/bin", "LANG=C.UTF-8",
                "/usr/bin/setpriv", "--no-new-privs", "/usr/bin/timeout", "--kill-after=2s", "25s", "/bin/sh", "-c", GUEST_SCRIPT]
        with input_guard(root, revision):
            if _state(root) != (engine, mode):
                raise ValueError("The sandbox changed before the command could start.")
            proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        with proc:
            try:
                return _communicate(proc, source)
            except subprocess.TimeoutExpired:
                raise ValueError("The Java client timed out. Check sandbox state before retrying.") from None
            finally:
                if proc.poll() is None:
                    with suppress(ProcessLookupError):
                        proc.kill()
    except OSError:
        raise ValueError("Could not access the sandbox Java source or start the guest process.") from None
