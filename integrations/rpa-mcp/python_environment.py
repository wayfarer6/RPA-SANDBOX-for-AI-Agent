"""Windows workspace Python 3.13 discovery and isolated MCP startup."""
import os
from pathlib import Path
import subprocess
import sys
import uuid


def prepare_windows_venv(workspace, report):
    """Find CPython 3.13 x64 before backing up an incompatible environment."""
    workspace = Path(workspace)
    interpreter = workspace / ".venv" / "Scripts" / "python.exe"
    probe = "import sys, struct; assert sys.implementation.name == 'cpython' and sys.version_info[:2] == (3, 13) and struct.calcsize('P') == 8 and not sysconfig.get_config_var('Py_GIL_DISABLED'); print(sys.executable)"
    probe = "import sysconfig; " + probe
    def resolve(command):
        try:
            result = subprocess.run([*command, "-c", probe], capture_output=True, text=True,
                                    timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return result.stdout.strip() if result.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    if interpreter.exists() and resolve([str(interpreter)]):
        return interpreter
    candidates = [["py", "-3.13"], [sys.executable]]
    for variable, suffix in (("LOCALAPPDATA", "Programs/Python/Python313/python.exe"),
                             ("ProgramFiles", "Python313/python.exe")):
        if os.environ.get(variable):
            candidates.append([str(Path(os.environ[variable]) / suffix)])
    base = next((found for candidate in candidates if (found := resolve(candidate))), None)
    if not base:
        raise RuntimeError("Install Python 3.13 (64-bit) with pip and Tcl/Tk from https://www.python.org/downloads/release/python-31316/ then retry setup.")
    directory = workspace / ".venv"
    if directory.exists():
        backup = workspace / (".venv-backup-" + uuid.uuid4().hex[:12])
        directory.rename(backup)
        report(f"Previous environment preserved in {backup.name}")
    report("Creating Python 3.13 workspace environment")
    subprocess.run([base, "-m", "venv", str(directory)], check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not resolve([str(interpreter)]):
        raise RuntimeError("The workspace environment must use Python 3.13 (64-bit).")
    return interpreter


VC_REDIST_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"


def check_windows_runtime():
    if os.name != "nt":
        return
    import ctypes
    missing = []
    for name in ("msvcp140.dll", "vcruntime140.dll"):
        try:
            ctypes.WinDLL(name)
        except OSError:
            missing.append(name)
    if missing:
        raise RuntimeError("Install Microsoft Visual C++ x64 Redistributable, then retry setup: "
                           + VC_REDIST_URL + " (missing: " + ", ".join(missing) + ")")


def prepare_mcp_workspace(raw):
    if not raw or not Path(raw).is_absolute():
        raise RuntimeError("Windows MCP requires RPA_WORKSPACE: choose an absolute workspace folder in the bundle settings.")
    workspace = Path(raw)
    workspace.mkdir(parents=True, exist_ok=True)
    config = workspace / "config"
    config.mkdir(exist_ok=True)
    from shared_worker import locked
    from hashlib import sha256
    requirements = Path(__file__).with_name("requirements.txt")
    if not requirements.exists():
        requirements = Path(__file__).resolve().parents[2] / "requirements.txt"
    report = lambda message: print(message, file=sys.stderr, flush=True)
    with locked(config / "python-setup.lock"):
        interpreter = prepare_windows_venv(workspace, report)
        check = subprocess.run([str(interpreter), str(Path(__file__).resolve()), "--check-runtime"],
                               capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if check.returncode:
            raise RuntimeError(check.stderr.strip())
        marker = workspace / ".venv" / ".rpa-mcp-requirements"
        digest = sha256(requirements.read_bytes()).hexdigest()
        if not marker.exists() or marker.read_text() != digest:
            report("Installing workspace packages with Python 3.13; see config/python-setup.log")
            log = config / "python-setup.log"
            with log.open("w", encoding="utf-8") as stream:
                result = subprocess.run([str(interpreter), "-m", "pip", "install", "-r", str(requirements)],
                                        stdout=stream, stderr=subprocess.STDOUT,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode:
                raise RuntimeError(f"Workspace package installation failed. See {log}")
            marker.write_text(digest)
    return interpreter


def bootstrap_mcp(script):
    if os.name != "nt":
        return None
    workspace = Path(os.environ.get("RPA_WORKSPACE", ""))
    interpreter = prepare_mcp_workspace(os.environ.get("RPA_WORKSPACE", ""))
    if Path(sys.executable).resolve() == interpreter.resolve():
        return None
    env = dict(os.environ, VIRTUAL_ENV=str(workspace / ".venv"))
    env["PATH"] = str(interpreter.parent) + os.pathsep + env.get("PATH", "")
    # Inherit the protocol streams; setup messages go only to stderr or the log.
    return subprocess.call([str(interpreter), str(script), *sys.argv[1:]], env=env)


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--prepare":
            print(prepare_mcp_workspace(sys.argv[2]))
        else:
            check_windows_runtime()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
