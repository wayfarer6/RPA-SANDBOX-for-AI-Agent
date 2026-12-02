"""Exercise the packaged Welcome UI and the real worker from an installed payload."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import sysconfig
import tempfile
import tkinter as tk

resources = Path(sys.argv[1]).resolve()
assert (resources / "server" / "isolated.py").is_file(), "Missing isolated MCP runtime"
sys.path.insert(0, str(resources))
with tempfile.TemporaryDirectory() as temp:
    workspace = Path(temp)
    os.environ["RPA_DESKTOP_PROFILE"] = str(workspace / "profile.json")
    from welcome import Welcome
    from runtime import PROFILE, environment, read, select, settings, write
    select(workspace)
    if os.name == "nt":
        sys.path.insert(0, str(resources / "server"))
        from python_environment import prepare_windows_venv, check_windows_runtime
        interpreter = prepare_windows_venv(workspace, print)
        assert prepare_windows_venv(workspace, print) == interpreter
        subprocess.run([str(interpreter), "-c", "import sys; assert sys.version_info[:2] == (3, 13); assert sys.prefix != sys.base_prefix"], check=True)
        check_windows_runtime()
    if os.name != "nt":
        subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(workspace / ".venv")], check=True)
        interpreter = workspace / ".venv/bin/python"
    site = subprocess.check_output([str(interpreter), "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], text=True).strip()
    # Reuse dependencies already installed by the packaging job in its test interpreter.
    Path(site, "packaging-check.pth").write_text(sysconfig.get_path("purelib") + "\n")
    root = tk.Tk()
    window = Welcome(root)
    root.update()
    assert "Welcome" in root.title() and len(window.pages) == 9
    from tkinter import ttk
    from archives import import_collection
    controls = window.connection_settings
    labels = {button.cget("text") for row in controls.winfo_children() for button in row.winfo_children()
              if isinstance(button, ttk.Button)}
    assert {"Open Recorder GUI", "Open Web UI"} <= labels
    window.vnc_password.set("sample-session-value")
    assert window.pages[4].master.tab(window.pages[4], "text") == "Sandboxes"
    assert {"Containerfile", "Containerfile.macos", "compose.yml", "docker_desktop.py",
            "podman_desktop.py", "start-desktop.sh", "workstation-wallpaper.svg", "rpa-glycin-bwrap"} <= {p.name for p in (resources / "ubuntu").iterdir()}
    window.save()
    assert (resources / "server/isolated.py").is_file(), "The installer omitted the isolated MCP server."
    assert (resources / "server/viewer_files.py").is_file(), "The installer omitted the viewer file transfer module."
    if os.name == "posix":
        window.notebook.select(window.pages[3])
        root.update()
        assert window.isolation_toggle.winfo_ismapped()
        assert window.private_sandboxes.get(), "New POSIX desktop MCP connections must be private."
        window.copy_config(False)
        copied = json.loads(root.clipboard_get())["mcpServers"]["rpa-sandbox-private"]
        assert copied["env"]["RPA_DESKTOP_MCP_MODE"] == "isolated"
        window.isolation_toggle.invoke()
        assert read(PROFILE, {})["mcp_mode"] == "workspace"
    assert "sample-session-value" not in (workspace / "config/desktop.json").read_text()
    for sample in ("juice-shop", "passkeys-eu"):
        import_collection(window.recordings.get(), resources / "collections" / (sample + ".zip"))
    window.refresh()
    assert {c["id"]: len(c["workflows"]) for c in window.collections} == {"juice-shop": 8, "passkeys-eu": 1}
    window.close()
    config = settings(workspace)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        config["port"] = probe.getsockname()[1]
    write(workspace / "config/desktop.json", config)
    env = environment(workspace, config)
    proc = subprocess.Popen([sys.executable, resources / "gateway.py"], env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert proc.stdout.readline().strip() == b"READY"
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
        client = sys.argv[2:] or [sys.executable, str(resources / "welcome.py")]
        reply = subprocess.run([*client, "--mcp"], input=request, text=True, capture_output=True,
                               timeout=180, env=env, check=True)
        tools = json.loads(reply.stdout)["result"]["tools"]
        assert any(tool["name"] == "rpa_list_workflows" for tool in tools)
        print(f"Welcome, settings, and MCP enumeration of {len(tools)} tools passed.")
    finally:
        proc.stdin.close()
        proc.wait(timeout=15)


if os.name == "posix":
    subprocess.run([sys.executable, str(Path(__file__).with_name("check_private.py")),
                    str(resources), *sys.argv[2:]], check=True)

# The Linux runner uses the same Compose API as the desktop engine.
if os.environ.get("RPA_CHECK_UBUNTU"):
    from docker_desktop import compose
    import importlib
    with tempfile.TemporaryDirectory(prefix="Sandbox QA ") as temp:
        workspace = Path(temp)
        engine = os.environ["RPA_CHECK_UBUNTU"]
        try:
            host, port, password = compose(workspace, engine=engine)
        except Exception:
            log = workspace / "sandbox" / f"{engine}-cpu.log"
            if log.exists():
                print(log.read_text(errors="replace")[-8000:], file=sys.stderr)
            raise
        try:
            info = {}
            importlib.import_module("gui_recorder-v7").capture_vnc_framebuffer(
                host, port, password, bbox=(0, 0, 4, 4), info_out=info,
                output_png=str(workspace / "probe.png"))
            assert info["fb_resolution"] == [1920, 1080]
            assert (workspace / "sandbox/volumes" / engine / "cpu/home/.config").is_dir()
            print("Verified the Ubuntu XFCE framebuffer and workspace home bind mount.")
        finally:
            compose(workspace, stop=True, engine=engine)
