"""Manage a workspace Ubuntu VNC container through Docker or Podman Compose."""
import argparse
import json
from tempfile import NamedTemporaryFile
from hashlib import sha256
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parent / "sandbox"
if not SOURCE.exists():
    SOURCE = Path(__file__).resolve().parents[2] / "test_environment/Container/ubuntu"


def compose(workspace, mode="cpu", stop=False, *, engine="docker", status=False, credentials=False, live=False, dispose=False):
    if engine not in ("docker", "podman"):
        raise ValueError("Choose docker or podman.")
    if mode not in ("cpu", "mesa", "nvidia"):
        raise ValueError("Choose CPU, Mesa GPU, or NVIDIA GPU.")
    workspace = Path(workspace).resolve()
    if not (workspace / "sandbox/compose.yml").exists():
        if status:
            return {"status": "not_created", "engine": engine, "mode": mode}
        if dispose:
            return None
    folder = workspace / "sandbox"
    recipe = folder / "recipe"
    if not (status or stop or credentials or live or dispose):
        recipe.mkdir(parents=True, exist_ok=True)
        for file in ("Containerfile", "Containerfile.macos", "start-desktop.sh"):
            (recipe / file).write_bytes((SOURCE / file).read_bytes().replace(b"\r\n", b"\n"))
        shutil.copyfile(SOURCE / "compose.yml", folder / "compose.yml")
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
    project = "rpa-" + sha256(os.fsencode(workspace)).hexdigest()[:12] + "-" + mode
    service = "nvidia-cdi" if mode == "nvidia" and not docker else mode
    engine_command = command[:]
    command += ["compose", "-p", project, "--profile", service, "-f", str(folder / "compose.yml")]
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
        run(["up", "-d", "--build", service])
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


def connection_info(workspace):
    state = json.loads((Path(workspace) / "config/sandbox.json").read_text())
    if state.get("status") != "running":
        raise ValueError("The workspace sandbox is stopped.")
    password = compose(workspace, engine=state["engine"], mode=state["mode"], credentials=True)
    return {"host": state["host"], "port": state["port"], "password": password}


def live_connection_info(workspace):
    path = Path(workspace) / "config/sandbox.json"
    if not path.is_file():
        raise ValueError("Start this sandbox before using desktop tools.")
    state = json.loads(path.read_text())
    if state.get("status") != "running" or state.get("mode") != "cpu":
        raise ValueError("Start this sandbox before using desktop tools.")
    host, port, password = compose(workspace, engine=state["engine"], mode="cpu", live=True)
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


def manage(workspace, action, engine="docker", mode="cpu", *, connection=False):
    if action == "status":
        return _manage(workspace, action, engine, mode, connection=connection)
    from shared_worker import locked
    config = Path(workspace).resolve() / "config"
    config.mkdir(parents=True, exist_ok=True)
    with locked(config / "sandbox-operation.lock"):
        return _manage(workspace, action, engine, mode, connection=connection)


def _manage(workspace, action, engine="docker", mode="cpu", *, connection=False):
    if action not in ("start", "stop", "status", "dispose"):
        raise ValueError("Choose start, stop, status, or dispose.")
    workspace = Path(workspace).resolve()
    state_file = workspace / "config/sandbox.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    if action == "dispose":
        return compose(workspace, engine=engine, mode="cpu", dispose=True)
    if action == "start" and state.get("status") == "running" and (engine, mode) != (state.get("engine"), state.get("mode")):
        raise ValueError("Stop the current workspace container before changing engine or graphics mode.")
    if action != "start":
        engine, mode = state.get("engine", engine), state.get("mode", mode)
    if action == "status":
        return compose(workspace, engine=engine, mode=mode, status=True)
    if action == "stop" and not state_file.exists():
        return {"status": "not_created"}
    result = compose(workspace, engine=engine, mode=mode, stop=action == "stop")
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
    args = parser.parse_args()
    result = connection_info(args.workspace) if args.action == "connection" else manage(args.workspace, args.action, args.engine, args.mode)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
