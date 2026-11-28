"""Start or stop the workspace's Ubuntu GUI using Docker Desktop Compose."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parent


def compose(workspace, mode="cpu", stop=False, *, engine="docker"):
    if mode not in ("cpu", "mesa", "nvidia"):
        raise ValueError("Choose CPU, Mesa GPU, or NVIDIA GPU.")
    workspace = Path(workspace).resolve()
    folder = workspace / "sandbox"
    recipe = folder / "recipe"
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
    command = [exe, "--context", "desktop-linux"] if docker else [exe]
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

    if stop:
        run(["stop", service])
        return None
    run(["up", "-d", "--build", service])
    binding = run(["port", service, "5900"], output=True).stdout.strip()
    # podman-compose reports only the port for our loopback-only mapping.
    if not docker and binding.isdecimal():
        binding = f"127.0.0.1:{binding}"
    host, _, port_text = binding.rpartition(":")
    if host != "127.0.0.1":
        raise RuntimeError(f"Could not find the local VNC port. See {logpath}")
    port = int(port_text)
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


def main(engine):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--mode", choices=("cpu", "mesa", "nvidia"), default="cpu")
    parser.add_argument("--stop", action="store_true")
    args = parser.parse_args()
    result = compose(args.workspace, args.mode, args.stop, engine=engine)
    if result:
        print(f"Ubuntu desktop ready at {result[0]}:{result[1]} (1920 × 1080).")


if __name__ == "__main__":
    main("docker")
