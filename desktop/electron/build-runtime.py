"""Download a pinned native CPython and stage the locked recorder runtime."""
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import urllib.request

HERE = Path(__file__).resolve().parent
RELEASE = "20261201"
TARGETS = {
    "Windows": ("x86_64-pc-windows-msvc", "f8d22ea1ca7274e0f48910911c0082b5b0562b1dd254d1aafa56887a2b4eee10"),
    "Linux": ("x86_64-unknown-linux-gnu", "74476ed07c13f985dec8d55715c71154c1b2e88c9bcd0ef3c3ed39e8e14fef0c"),
}


def build(work):
    if platform.system() not in TARGETS or platform.machine().lower() not in {"x86_64", "amd64"}:
        raise SystemExit("Use a native Windows or Linux x64 builder.")
    target, digest = TARGETS[platform.system()]
    work.mkdir(parents=True, exist_ok=False)
    archive = work / "cpython.tar.gz"
    url = (f"https://github.com/astral-sh/python-build-standalone/releases/download/{RELEASE}/"
           f"cpython-3.13.18%2B{RELEASE}-{target}-install_only.tar.gz")
    with urllib.request.urlopen(url, timeout=90) as remote, archive.open("wb") as output:
        sha = hashlib.sha256()
        while chunk := remote.read(1024 * 1024):
            sha.update(chunk)
            output.write(chunk)
    if sha.hexdigest() != digest:
        raise SystemExit("The CPython archive did not match the pinned SHA-256.")
    with tarfile.open(archive, "r:gz") as source:
        source.extractall(work, filter="data")
    python_root = work / "python"
    interpreter = python_root / ("python.exe" if os.name == "nt" else "bin/python3")
    wheels = work / "wheels"
    lock = HERE / "recorder-wheels.lock"
    subprocess.run([str(interpreter), "-I", "-m", "pip", "--isolated", "download",
                    "--require-hashes", "--only-binary=:all:", "--dest", str(wheels), "-r", str(lock)], check=True)
    subprocess.run(["node", str(HERE / "runtime-stage.cjs"), "--without-tk",
                    "--python-root", str(python_root), "--resources", str(work / "resources"),
                    "--wheelhouse", str(wheels), "--requirements-file", str(lock)], check=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
