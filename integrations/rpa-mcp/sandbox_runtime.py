"""Manage a workspace Ubuntu VNC container through Docker or Podman Compose."""
import argparse
import csv
import json
from tempfile import NamedTemporaryFile
from hashlib import sha256
import os
import re
import stat
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parent / "sandbox"
if not SOURCE.exists():
    SOURCE = Path(__file__).resolve().parents[2] / "test_environment/Container/ubuntu"


GRAPHICS_MODES = ("cpu", "mesa", "nvidia")


def graphics_platform_error(engine, mode):
    if sys.platform == "darwin" and mode != "cpu" and (engine != "podman" or mode != "mesa"):
        return "On macOS, only Podman Mesa can use a GPU-enabled Linux VM. Docker Desktop and NVIDIA are CPU-only here."
    return None


GPU_ID = r"(?:drm-[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]|GPU-[0-9a-fA-F-]{36}|mesa-podman-vm)"


def gpu_inventory(engine, mode, *, sys_drm=Path("/sys/class/drm"), dev_drm=Path("/dev/dri")):
    """Discover physical candidates without starting a container; not a workload health check."""
    if mode == "cpu" or graphics_platform_error(engine, mode):
        return []
    if mode == "mesa":
        endpoint = os.environ.get("DOCKER_HOST" if engine == "docker" else "CONTAINER_HOST", "")
        if endpoint and not endpoint.startswith("unix://"):
            return []
        if sys.platform == "darwin":
            # The native host cannot enumerate the Linux guest's render nodes.
            return [{"id": "mesa-podman-vm", "mode": mode, "name": "Podman VM Vulkan device (not verified)",
                     "render_node": "/dev/dri/renderD128"}] if engine == "podman" else []
        if not sys.platform.startswith("linux"):
            return []
        devices = []
        for entry in sorted(sys_drm.glob("renderD*")):
            node = dev_drm / entry.name
            if not re.fullmatch(r"renderD[0-9]+", entry.name):
                continue
            try:
                pci = (entry / "device").resolve(strict=True)
                vendor = (pci / "vendor").read_text().strip().lower()
                model = (pci / "device").read_text().strip().lower()
                st = node.stat()
            except OSError:
                continue
            if not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]", pci.name):
                continue
            if not stat.S_ISCHR(st.st_mode) or not re.fullmatch(r"0x[0-9a-f]{4}", model):
                continue
            name = {"0x1002": "AMD Radeon", "0x8086": "Intel"}.get(vendor)
            if name:
                devices.append({"id": "drm-" + pci.name, "mode": mode, "name": f"{name} {model} ({pci.name})",
                                "render_node": str(node), "render_group": str(st.st_gid)})
        return devices
    if mode != "nvidia" or sys.platform == "darwin":
        return []
    exe = shutil.which("nvidia-smi")
    if not exe and sys.platform.startswith("linux") and Path("/usr/lib/wsl/lib/nvidia-smi").is_file():
        exe = "/usr/lib/wsl/lib/nvidia-smi"
    if not exe:
        return []
    try:
        result = subprocess.run([exe, "--query-gpu=index,uuid,name", "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError):
        return []
    devices = []
    for row in csv.reader(result.stdout[:32768].splitlines(), skipinitialspace=True):
        if len(row) == 3 and re.fullmatch(r"[0-9]{1,5}", row[0]) and re.fullmatch(r"GPU-[0-9a-fA-F-]{36}", row[1]):
            devices.append({"id": row[1], "mode": mode, "name": row[2][:120], "index": row[0]})
    return devices


def saved_gpu_device(workspace, engine, mode):
    path = Path(workspace) / "config/sandbox.json"
    try:
        return json.loads(path.read_text()).get("gpu_pins", {}).get(f"{engine}:{mode}")
    except FileNotFoundError:
        return None


def select_gpu(engine, mode, device_id=None, *, devices=None):
    if mode == "cpu":
        if device_id is not None:
            raise ValueError("device_id applies only to GPU modes.")
        return None
    if device_id is not None and (not isinstance(device_id, str) or not re.fullmatch(GPU_ID, device_id)):
        raise ValueError("Use a GPU device_id reported by sandbox status.")
    devices = gpu_inventory(engine, mode) if devices is None else devices
    if device_id is not None:
        device = next((item for item in devices if item["id"] == device_id), None)
        if device is None:
            raise ValueError("The selected GPU is unavailable; refresh sandbox status or choose a different GPU.")
        return device
    if not devices:
        raise ValueError("No matching GPU device was discovered on this host.")
    if len(devices) != 1:
        raise ValueError("Several compatible GPUs were found. Choose a device_id from sandbox status.")
    return devices[0]


def docker_nvidia_uses_cdi():
    """Native Linux Docker uses CDI; keep Windows and WSL GPU requests intact."""
    if not sys.platform.startswith("linux"):
        return False
    try:
        kernel = Path("/proc/sys/kernel/osrelease").read_text().lower()
    except OSError:
        kernel = ""
    return not ("microsoft" in kernel or os.environ.get("WSL_INTEROP") or os.environ.get("WSL_DISTRO_NAME"))


def compose_recipe(template, *, docker, mode):
    if not docker or mode != "nvidia" or docker_nvidia_uses_cdi():
        return template
    # Keep the nvidia service name and workspace identity for existing containers.
    cdi = '    devices:\n      - "${RPA_DOCKER_NVIDIA_CDI:-nvidia.com/gpu=0}"\n'
    if template.count(cdi) != 1:
        raise ValueError("The NVIDIA Compose recipe is missing its CDI device entry.")
    legacy = """    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ["${RPA_NVIDIA_DEVICE:-0}"]
              capabilities: [gpu]
"""
    return template.replace(cdi, legacy, 1)


def compose(workspace, mode="cpu", stop=False, *, engine="docker", status=False, credentials=False, live=False, dispose=False, gpu=None):
    if engine not in ("docker", "podman"):
        raise ValueError("Choose docker or podman.")
    if mode not in GRAPHICS_MODES:
        raise ValueError("Choose CPU, Mesa GPU, or NVIDIA GPU.")
    workspace = Path(workspace).resolve()
    if not (status or stop or credentials or live or dispose):
        if reason := graphics_platform_error(engine, mode):
            raise ValueError(reason)
    if not (workspace / "sandbox/compose.yml").exists():
        if status:
            return {"status": "not_created", "engine": engine, "mode": mode}
        if dispose:
            return None
    folder = workspace / "sandbox"
    recipe = folder / "recipe"
    if not (status or stop or credentials or live or dispose):
        recipe.mkdir(parents=True, exist_ok=True)
        for file in ("Containerfile", "Containerfile.macos", "start-desktop.sh", "workstation-wallpaper.svg", "rpa-glycin-bwrap",
                     "browser-integration.sh", "firefox-keepassxc-policies.json"):
            (recipe / file).write_bytes((SOURCE / file).read_bytes().replace(b"\r\n", b"\n"))
        template = (SOURCE / "compose.yml").read_text(encoding="utf-8")
        (folder / "compose.yml").write_text(compose_recipe(template, docker=engine == "docker", mode=mode),
                                           encoding="utf-8")
        home = folder / "volumes" / engine / mode / "home"
        home.mkdir(mode=0o700, parents=True, exist_ok=True)
    docker = engine == "docker"
    if os.name == "nt":
        programs = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        fallback = programs / ("Docker/Docker/resources/bin/docker.exe" if docker else "RedHat/Podman/podman.exe")
    else:
        fallback = Path("/Applications/Docker.app/Contents/Resources/bin/docker" if docker else "/opt/podman/bin/podman")
    exe = shutil.which(engine) or (str(fallback) if fallback.is_file() else None)
    if not exe:
        raise RuntimeError(f"Open {engine.title()} Desktop and install its CLI and Compose provider.")
    command = [exe, "--context", "desktop-linux"] if docker and sys.platform in ("darwin", "win32") else [exe]
    env = dict(os.environ, PATH=str(Path(exe).parent) + os.pathsep + os.environ.get("PATH", ""),
               RPA_ENGINE=engine, RPA_MODE=mode, RPA_STAGE="cpu" if mode == "cpu" else "gpu",
               RPA_RECIPE="Containerfile.macos" if sys.platform == "darwin" else "Containerfile")
    # A rootless Podman user maps to the existing Ubuntu user inside the guest.
    if not docker:
        info = subprocess.run(command + ["info", "--format", "{{.Host.Security.Rootless}}"],
                              env=env, capture_output=True, text=True, timeout=20)
        if info.returncode:
            raise RuntimeError("Start the engine in Podman Desktop and try again.")
        if info.stdout.strip() == "true":
            env["RPA_USERNS"] = "keep-id:uid=1000,gid=1000"
    if (sys.platform.startswith("linux") or (sys.platform == "darwin" and not docker)) and not env.get("RPA_USERNS") and os.getuid():
        env["RPA_UID"] = str(os.getuid())
    if not docker and sys.platform.startswith("linux"):
        env["RPA_VOLUME_MODE"] = "rw,Z"
    if os.name == "nt":
        env["RPA_NVIDIA_CDI"] = "nvidia.com/gpu=all"
    if docker and os.name == "nt":
        contexts = subprocess.run([exe, "context", "ls", "--format", "{{.Name}}"], env=env,
                                  capture_output=True, text=True, timeout=15, check=True)
        if "desktop-linux" not in contexts.stdout.splitlines():
            command = [exe, "--host", "npipe:////./pipe/docker_engine"]
    if mode == "mesa" and sys.platform.startswith("linux"):
        node = Path("/dev/dri/renderD128")
        if node.exists():
            env.setdefault("RPA_RENDER_GROUP", str(node.stat().st_gid))
    if gpu is not None:
        if mode == "mesa":
            env["RPA_RENDER_NODE"] = gpu["render_node"]
            if "render_group" in gpu:
                env["RPA_RENDER_GROUP"] = gpu["render_group"]
        elif mode == "nvidia":
            env["RPA_DOCKER_NVIDIA_CDI"] = "nvidia.com/gpu=" + gpu["id"]
            env["RPA_NVIDIA_DEVICE"] = gpu["id"]
            # CDI names are resolved against the current host index; persistence uses the UUID.
            env["RPA_NVIDIA_CDI"] = "nvidia.com/gpu=" + gpu["index"]
    project = "rpa-" + sha256(os.fsencode(workspace)).hexdigest()[:12] + "-" + mode
    service = "nvidia-cdi" if mode == "nvidia" and not docker else mode
    engine_command = command[:]
    provider = shutil.which("podman-compose") if not docker and sys.platform.startswith("linux") else None
    profile_args = ["--profile", service]
    if provider:
        help_text = subprocess.run([provider, "--help"], capture_output=True, text=True, timeout=10, check=True).stdout
        if "--profile" not in help_text:
            profile_args = []
    command = ([provider] if provider else command + ["compose"]) + [
        "-p", project, *profile_args, "-f", str(folder / "compose.yml")]
    if not docker and sys.platform.startswith("linux") and mode == "mesa" and env.get("RPA_USERNS"):
        env["RPA_RENDER_GROUP"] = "keep-groups"
    logpath = folder / f"{engine}-{mode}.log"

    def run(args, *, output=False, check=True):
        with logpath.open("a", encoding="utf-8") as log:
            result = subprocess.run(command + args, cwd=folder, env=env, text=True,
                                    stdout=subprocess.PIPE if output else log, stderr=log,
                                    timeout=3600 if args[0] == "up" else 45)
        if check and result.returncode:
            raise RuntimeError(f"Compose {args[0]} failed. See {logpath}")
        return result

    if credentials or live:
        password = run(["exec", "-T", service, "sh", "-c", 'cat "/tmp/runtime-$(id -u)/vnc-password"'], output=True).stdout.strip()
        if not live:
            return password
    if dispose:
        run(["down", "--volumes"])
        return None
    if status:
        ids = (run(["ps", "-q", service], output=True).stdout.split() if docker else
               _podman_container_ids(engine_command, project, service, env, include_stopped=True))
        containers = []
        if ids:
            result = subprocess.run(engine_command + ["inspect", *ids], env=env,
                                    text=True, capture_output=True, timeout=45, check=True)
            containers = [{"name": row.get("Name", "").lstrip("/"),
                           "state": row.get("State", {}).get("Status", "")}
                          for row in json.loads(result.stdout)]
        return {"engine": engine, "mode": mode,
                "status": "running" if any(row["state"] == "running" for row in containers) else "stopped",
                "containers": containers, "log": str(logpath)}
    if stop:
        run(["stop", service])
        return None
    if not live:
        try:
            run(["up", "-d", "--build", service])
        except RuntimeError as exc:
            if mode == "mesa" and sys.platform == "darwin":
                raise ValueError("Podman Mesa failed. Check that the selected Podman Machine uses libkrun, "
                                 f"exposes /dev/dri/renderD128 and can access it. See {logpath.name}.") from exc
            if mode != "cpu":
                raise ValueError(f"{engine.title()} {mode} failed. Check the host GPU device and runtime. See {logpath.name}.") from exc
            raise
    host, port = _vnc_binding(run, engine_command, project, service, docker, env, logpath)
    if live:
        if not password:
            raise ValueError("The sandbox VNC password is not available.")
        return host, port, password
    for _ in range(40):
        ready = run(["exec", "-T", service, "sh", "-c",
                     'pgrep -x xfwm4 >/dev/null && pgrep -x xfdesktop >/dev/null && pgrep -x xfce4-panel >/dev/null && cat "/tmp/runtime-$(id -u)/vnc-password"'],
                    output=True, check=False)
        if ready.returncode == 0:
            try:
                with socket.create_connection((host, port), timeout=2) as sock:
                    if sock.recv(12).startswith(b"RFB "):
                        return host, port, ready.stdout.strip()
            except OSError:
                pass
        time.sleep(.5)
    run(["logs", "--tail", "30", service], check=False)
    raise RuntimeError(f"Ubuntu XFCE did not become ready. See {logpath}")



def _podman_container_ids(engine_command, project, service, env, *, include_stopped=False):
    args = ["ps"]
    if include_stopped:
        args.append("--all")
    result = subprocess.run(
        engine_command + args + ["--filter", f"label=com.docker.compose.project={project}",
                                 "--filter", f"label=com.docker.compose.service={service}",
                                 "--quiet"],
        env=env, capture_output=True, text=True, timeout=45, check=True,
    )
    ids = result.stdout.split()
    if any(not container.isascii() or not container.isalnum() for container in ids):
        raise RuntimeError("Podman returned an invalid container ID.")
    return ids


def _vnc_binding(run, engine_command, project, service, docker, env, logpath):
    result = run(["port", service, "5900"], output=True, check=docker)
    binding = result.stdout.strip() if result.returncode == 0 else ""
    if not docker and not binding:
        # podman-compose 1.3.0 cannot parse a blank published port in
        # 127.0.0.1::5900; the engine knows which ephemeral port it assigned.
        # Resolve the ID using exact project and service labels. Older providers
        # also reject a service argument in Compose ps.
        container_ids = _podman_container_ids(engine_command, project, service, env)
        if len(container_ids) == 1:
            result = subprocess.run(
                engine_command + ["port", container_ids[0], "5900/tcp"],
                env=env, capture_output=True, text=True, timeout=45,
            )
            if result.returncode == 0:
                binding = result.stdout.strip()
    # Some Compose versions return only the port for the loopback-only mapping.
    if not docker and binding.isdecimal():
        binding = f"127.0.0.1:{binding}"
    host, _, port_text = binding.rpartition(":")
    if host != "127.0.0.1" or not port_text.isascii() or not port_text.isdecimal():
        raise RuntimeError(f"Could not find the local VNC port. See {logpath}")
    port = int(port_text)
    if not 1 <= port <= 65535:
        raise RuntimeError(f"Invalid local VNC port. See {logpath}")
    return host, port


def external_vnc(workspace):
    path = Path(workspace) / "external-vnc.json"
    try:
        path.lstat()
    except FileNotFoundError:
        return None
    from isolated import read_private_json
    state = read_private_json(path)
    if (not isinstance(state, dict) or set(state) != {"port", "password", "enabled"}
            or type(state["port"]) is not int or not 1 <= state["port"] <= 65535
            or not isinstance(state["password"], str) or type(state["enabled"]) is not bool):
        raise ValueError("Invalid operator VNC assignment.")
    return state


def probe_external_vnc(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2) as client:
            with client.makefile("rb") as stream:
                return re.fullmatch(rb"RFB [0-9]{3}\.[0-9]{3}\n", stream.read(12)) is not None
    except OSError:
        return False


def external_connection(state):
    if not state["enabled"]:
        raise ValueError("The assigned VNC desktop is stopped.")
    return {"host": "127.0.0.1", "port": state["port"], "password": state["password"]}


def connection_info(workspace):
    if (external := external_vnc(workspace)) is not None:
        return external_connection(external)
    state = json.loads((Path(workspace) / "config/sandbox.json").read_text())
    if state.get("status") != "running":
        raise ValueError("The workspace sandbox is stopped.")
    password = compose(workspace, engine=state["engine"], mode=state["mode"], credentials=True)
    return {"host": state["host"], "port": state["port"], "password": password}


def live_connection_info(workspace):
    if (external := external_vnc(workspace)) is not None:
        return external_connection(external)
    path = Path(workspace) / "config/sandbox.json"
    if not path.is_file():
        raise ValueError("Start this sandbox before using desktop tools.")
    state = json.loads(path.read_text())
    if state.get("status") != "running" or state.get("mode") not in GRAPHICS_MODES:
        raise ValueError("Start this sandbox before using desktop tools.")
    host, port, password = compose(workspace, engine=state["engine"], mode=state["mode"], live=True)
    return {"host": host, "port": port, "password": password}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, indent=2)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def manage(workspace, action, engine="docker", mode="cpu", *, connection=False, device_id=None):
    if action == "status":
        return _manage(workspace, action, engine, mode, connection=connection, device_id=device_id)
    from shared_worker import locked
    config = Path(workspace).resolve() / "config"
    config.mkdir(parents=True, exist_ok=True)
    with locked(config / "sandbox-operation.lock"):
        return _manage(workspace, action, engine, mode, connection=connection, device_id=device_id)


def _manage(workspace, action, engine="docker", mode="cpu", *, connection=False, device_id=None):
    if action not in ("start", "stop", "status", "dispose"):
        raise ValueError("Choose start, stop, status, or dispose.")
    workspace = Path(workspace).resolve()
    if (external := external_vnc(workspace)) is not None:
        if action == "dispose":
            return None
        if action == "start":
            if mode != "cpu" or device_id is not None:
                raise ValueError("Graphics are managed by the assigned VNC desktop.")
            if not probe_external_vnc(external["port"]):
                raise ValueError("Start the assigned VNC desktop or its tunnel first.")
        if action in ("start", "stop"):
            external["enabled"] = action == "start"
            write_json(workspace / "external-vnc.json", external)
            return {"status": "running" if action == "start" else "stopped", "backend": "external_vnc"}
        status = ("running" if probe_external_vnc(external["port"]) else "unreachable") if external["enabled"] else "stopped"
        return {"status": status, "backend": "external_vnc"}
    state_file = workspace / "config/sandbox.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    if engine not in ("docker", "podman"):
        raise ValueError("Choose docker or podman.")
    profiles = workspace / "sandbox" / "volumes" / engine
    modes = tuple(item for item in GRAPHICS_MODES if (profiles / item / "home").is_dir())
    if action == "dispose":
        for item in dict.fromkeys((*modes, state.get("mode", "cpu"))):
            if item not in GRAPHICS_MODES:
                raise ValueError("The saved sandbox graphics mode is invalid.")
            compose(workspace, engine=engine, mode=item, dispose=True)
        return None
    if action == "start":
        if reason := graphics_platform_error(engine, mode):
            raise ValueError(reason)
        for item in modes:
            if item != mode and compose(workspace, engine=engine, mode=item, status=True)["status"] == "running":
                raise ValueError("Stop the current workspace container before changing graphics mode.")
    if action == "start" and state.get("status") == "running" and (engine, mode) != (state.get("engine"), state.get("mode")):
        raise ValueError("Stop the current workspace container before changing engine or graphics mode.")
    if action != "start":
        engine, mode = state.get("engine", engine), state.get("mode", mode)
    if action == "status":
        result = compose(workspace, engine=engine, mode=mode, status=True)
        result["device_id"] = state.get("device_id")
        result["available_gpu_devices"] = [
            {name: item[name] for name in ("id", "name", "mode")}
            for candidate in ("mesa", "nvidia") for item in gpu_inventory(engine, candidate)]
        return result
    if action == "stop" and not state_file.exists():
        return {"status": "not_created"}
    gpu = None
    if action == "start":
        requested = device_id
        if requested is None and mode != "cpu":
            requested = state.get("gpu_pins", {}).get(f"{engine}:{mode}")
        gpu = select_gpu(engine, mode, requested)
        selected = gpu["id"] if gpu else None
        if state.get("status") == "running" and state.get("device_id") != selected:
            raise ValueError("Stop the current workspace container before changing its GPU.")
        if gpu is not None:
            state.setdefault("gpu_pins", {})[f"{engine}:{mode}"] = selected
        state["device_id"] = selected
        # Preserve the attempted mode for status/stop even if readiness fails after Compose starts.
        if (engine, mode) != (state.get("engine"), state.get("mode")):
            state.update(engine=engine, mode=mode, status="starting")
        if state.get("status") != "running":
            write_json(state_file, state)
    result = compose(workspace, engine=engine, mode=mode, stop=action == "stop", gpu=gpu)
    state.update(engine=engine, mode=mode, status="running" if result else "stopped")
    if result:
        host, port, password = result
        os.environ["RPA_WORKSPACE"] = str(workspace)
        from vnc_profile import save_password
        save_password(host, port, password)
        state.update(host=host, port=port)
        os.environ.update(RPA_VNC_HOST=host, RPA_VNC_PORT=str(port), VNC_PASSWORD=password)
        # Welcome and the extension use the same workspace target.
        desktop_file = workspace / "config/desktop.json"
        config = json.loads(desktop_file.read_text()) if desktop_file.exists() else {}
        config.update(host=host, vnc_port=port)
        desktop_file.parent.mkdir(parents=True, exist_ok=True)
        write_json(desktop_file, config)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    write_json(state_file, state)
    return result if connection else state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("action", choices=("start", "stop", "status", "connection"))
    parser.add_argument("--engine", choices=("docker", "podman"), default="docker")
    parser.add_argument("--mode", choices=("cpu", "mesa", "nvidia"), default="cpu")
    parser.add_argument("--device-id")
    args = parser.parse_args()
    result = connection_info(args.workspace) if args.action == "connection" else manage(args.workspace, args.action, args.engine, args.mode, device_id=args.device_id)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
