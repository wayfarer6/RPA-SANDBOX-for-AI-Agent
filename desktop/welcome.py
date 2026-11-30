"""The desktop Welcome window and Codex stdio entry point."""
from functools import partial
import json
import os
from pathlib import Path
import queue
import secrets
import socket
import subprocess
import sys
import threading
import webbrowser

from runtime import HERE, PROFILE, SERVER, environment, launcher_command, python, read, select, settings, write, prepare_windows_venv, workspace_catalog, workspace_identifier, desktop_entries, environment_workspace, environment_ready, isolated_engine, isolated_root, mcp_mode

if __name__ == "__main__" and sys.argv[1:] == ["--mcp"]:
    from gateway import stdio
    try:
        stdio()
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"RPA Sandbox MCP: {exc}")
    sys.exit(0)

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

sys.path.insert(0, str(SERVER))
sys.path.insert(0, str(HERE / "ubuntu" if (HERE / "ubuntu").is_dir() else HERE.parent / "test_environment/Container/ubuntu"))
from docker_desktop import compose
from agent_sandboxes import AgentSandboxes, operator as sandbox_operator
from archives import export_collection, import_collection
from collection_icons import from_file as load_collection_icon, portable as portable_icon
from collection_store import (COLLECTION_ICONS, DEFAULT_ICON, WORKFLOW_ID, create_collection,
                              get_collection_icon_image, list_collections, set_collection_icon,
                              set_collection_icon_image, set_member)


ICON_GLYPHS = {"folder": "📁", "document": "📄", "spreadsheet": "📊", "mail": "✉",
               "calendar": "📅", "browser": "🌐", "automation": "⚙"}


def install(workspace, config, report):
    owner = environment_workspace(workspace)
    if owner != Path(workspace).resolve():
        if not environment_ready(owner):
            raise ValueError(f"The shared environment is not ready. Set it up in {owner} first.")
        report(f"Using the ready environment from {owner}")
        return
    interpreter = python(workspace)
    env = environment(workspace, config)
    marker = workspace / ".venv" / ".rpa-ready.json"
    if os.name == "nt":
        interpreter = prepare_windows_venv(workspace, report)
        check = subprocess.run([interpreter, SERVER / "python_environment.py", "--check-runtime"],
                               capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if check.returncode:
            raise RuntimeError(check.stderr.strip())
    marker.unlink(missing_ok=True)
    steps = []
    if not interpreter.exists():
        steps.append(("Creating the virtual environment", [sys.executable, "-m", "venv", workspace / ".venv"]))
    steps.extend([
        ("Installing packages", [interpreter, "-m", "pip", "install", "-r", HERE / "requirements.txt"]),
        ("Preparing OCR", [interpreter, SERVER / "gui_recorder-v7.py", "--ocr-warmup", "--languages", "ko,en"]),
    ])
    log = workspace / "config" / "setup.log"
    with log.open("w", encoding="utf-8") as stream:
        for name, args in steps:
            report(name)
            result = subprocess.run(args, env=env, stdout=stream, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(f"{name} failed. See {log}")
    write(marker, {"python": str(interpreter)})


class Welcome:
    @property
    def busy(self):
        return getattr(self, "_busy", False)

    @busy.setter
    def busy(self, value):
        previous = getattr(self, "_busy", False)
        self._busy = value
        if previous == value:
            return
        if value:
            self._busy_controls = []
            def lock(parent):
                for widget in parent.winfo_children():
                    if isinstance(widget, (ttk.Entry, ttk.Combobox, ttk.Checkbutton, ttk.Button)):
                        if not widget.instate(["disabled"]) and not (isinstance(widget, ttk.Button) and widget.cget("text") == "Open Latest Log"):
                            self._busy_controls.append(widget)
                            widget.state(["disabled"])
                    lock(widget)
            lock(self.root)
        else:
            for widget in getattr(self, "_busy_controls", []):
                if widget.winfo_exists():
                    widget.state(["!disabled"])
            self._busy_controls = []
            if hasattr(self, "dependency_button"):
                self.show_members()

    def __init__(self, root):
        self.root = root
        root.tk.call("::msgcat::mclocale", "en")
        root.title("RPA Sandbox · Welcome")
        root.geometry("920x720")
        root.minsize(860, 680)
        root.report_callback_exception = self.show_error
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.gateway = None
        self.http_server = None
        self.recorders = {}
        self.session_passwords = {}
        self.multiview = None
        self.multiview_url = ""
        self.desktop_snapshot = []
        self.desktop_refreshing = False
        self.busy = False
        self.target_checked = None
        self.next_step = tk.StringVar()
        self.events = queue.Queue()
        self.status = tk.StringVar(value="Choose a workspace, then select Set Up Environment.")
        self.mcp_status = tk.StringVar(value="Off")
        self.workspace = Path(read(PROFILE, {}).get("workspace", Path.home() / "RPA-Sandbox"))
        self.config = settings(self.workspace)
        self.path = tk.StringVar(value=str(self.workspace))
        self.recordings = tk.StringVar()
        self.host = tk.StringVar()
        self.vnc_port = tk.StringVar()
        self.vnc_password = tk.StringVar()
        for target_field in (self.host, self.vnc_port):
            target_field.trace_add("write", lambda *_: self.vnc_password.set(""))
        self.port = tk.StringVar()
        self.private_sandboxes = tk.BooleanVar(value=mcp_mode(read(PROFILE, {})) == "isolated")
        shell = ttk.Frame(root, padding=20)
        shell.pack(fill="both", expand=True)
        icon = tk.PhotoImage(master=root, file=str(HERE / "icon.png"))
        root.iconphoto(True, icon)
        self.header_icon = icon.subsample(4)
        ttk.Label(shell, text="  RPA Sandbox", image=self.header_icon, compound="left", font=("TkDefaultFont", 24, "bold")).pack(anchor="w", pady=(0, 12))
        ttk.Label(shell, text="Set up once, connect a desktop, then choose a workflow to replay.").pack(anchor="w")
        ttk.Label(shell, textvariable=self.next_step, wraplength=780, foreground="#245b87").pack(anchor="w", pady=(5, 8))
        notebook = self.notebook = ttk.Notebook(shell)
        notebook.pack(fill="both", expand=True)
        self.pages = []
        for title in ("1  Environment", "2  Recordings", "3  Collections", "4  MCP Server", "5  View Sandbox",
                      "6  Agent Sandboxes"):
            page = ttk.Frame(notebook, padding=18)
            notebook.add(page, text=title)
            self.pages.append(page)
        a, b, c, d, e, f = self.pages
        ttk.Label(a, text="Personal workspaces · shared OCR").pack(anchor="w")
        self.workspace_picker = ttk.Combobox(a, state="readonly", width=80)
        self.workspace_picker.pack(fill="x", pady=(2, 5))
        self.workspace_picker.bind("<<ComboboxSelected>>", lambda event: self.select_workspace(self.workspace_picker.get()))
        ttk.Label(a, text="New here? Start with Ubuntu Sandbox below.").pack(anchor="w", pady=(0, 5))
        self.field(a, "Workspace folder", self.path, self.choose_workspace)
        ttk.Label(a, text="Packages are installed in .venv. OCR assets are stored in .venv/models.").pack(anchor="w", pady=7)
        if os.name == "nt":
            ttk.Label(a, text="Windows: use Python 3.13 (64-bit) with pip and Tcl/Tk.").pack(anchor="w")
            self.button(a, "Download Python 3.13 for Windows (64-bit)",
                        lambda: webbrowser.open("https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe"))
        if os.name == "nt":
            self.button(a, "Download Microsoft Visual C++ x64 Redistributable",
                        lambda: webbrowser.open("https://aka.ms/vs/17/release/vc_redist.x64.exe"))
        self.env_status = ttk.Label(a)
        self.env_status.pack(anchor="w")
        self.include_sandbox = tk.BooleanVar(value=False)
        ttk.Checkbutton(a, text="Also set up the Ubuntu GUI container", variable=self.include_sandbox).pack(anchor="w")
        environment_actions = ttk.Frame(a)
        environment_actions.pack(anchor="w", pady=3)
        ttk.Button(environment_actions, text="Start with Ubuntu Sandbox", command=self.begin_sandbox).pack(side="left", padx=(0, 6))
        ttk.Button(environment_actions, text="Set Up Environment", command=self.prepare).pack(side="left", padx=(0, 6))
        ttk.Button(environment_actions, text="Reuse Ready Environment…", command=self.reuse_environment).pack(side="left")
        self.field(b, "Recordings and collections folder", self.recordings, self.choose_recordings)
        self.field(b, "VNC host", self.host)
        self.field(b, "VNC port", self.vnc_port)
        self.field(b, "VNC password (optional, this session only)", self.vnc_password, masked=True)
        ttk.Label(b, text="Using the bundled sandbox? Start it in View Sandbox; its connection is filled in automatically.",
                  wraplength=780).pack(anchor="w", pady=(0, 5))
        actions = ttk.Frame(b)
        actions.pack(anchor="w", pady=(6, 0))
        for label, action in (("Save Settings", self.save), ("Check Connection", self.check_target), ("Open Recorder GUI", self.open_recorder),
                              ("Open Web UI", lambda: self.open_recorder("web"))):
            ttk.Button(actions, text=label, command=action).pack(side="left", padx=(0, 6))
        ttk.Label(b, text="To replay: open the Web UI, choose a script, enter its required inputs, and select Replay.\n"
                  "For website examples, use full screen with a stable toolbar and dismiss browser popups first.",
                  wraplength=780).pack(anchor="w", pady=(9, 0))
        samples = ttk.Frame(c)
        samples.pack(fill="x", pady=(0, 8))
        ttk.Label(samples, text="Try an example:").pack(side="left")
        self.sample = ttk.Combobox(samples, state="readonly", values=("juice-shop", "passkeys-eu"), width=18)
        self.sample.current(0)
        self.sample.pack(side="left", padx=8)
        ttk.Button(samples, text="Import Bundled Example", command=self.load_sample).pack(side="left")
        ttk.Label(c, text="Juice Shop needs a running test site and its base URL. Passkeys also need a pre-enrolled demo passkey.",
                  wraplength=780).pack(anchor="w", pady=(0, 6))
        picker = ttk.Frame(c)
        picker.pack(fill="x")
        self.collection = ttk.Combobox(picker, state="readonly", width=43)
        self.collection.pack(side="left", fill="x", expand=True)
        ttk.Label(picker, text="Icon:").pack(side="left", padx=(12, 4))
        self.collection_icon = ttk.Combobox(picker, state="disabled", width=17,
            values=tuple(f"{ICON_GLYPHS[icon]}  {icon.title()}" for icon in COLLECTION_ICONS))
        self.collection_icon.pack(side="left")
        self.collection_icon.bind("<<ComboboxSelected>>", self.change_collection_icon)
        self.collection.bind("<<ComboboxSelected>>", lambda event: self.show_members())
        icon_controls = ttk.Frame(c)
        icon_controls.pack(fill="x", pady=(3, 0))
        self.collection_image = ttk.Label(icon_controls, text="No custom icon")
        self.collection_image.pack(side="left", padx=(0, 8))
        self.choose_icon_button = ttk.Button(icon_controls, text="Choose Icon Image…", command=self.choose_collection_icon)
        self.choose_icon_button.pack(side="left", padx=(0, 4))
        self.remove_icon_button = ttk.Button(icon_controls, text="Remove Image", command=self.remove_collection_icon)
        self.remove_icon_button.pack(side="left")
        self.members = tk.Listbox(c, height=6, exportselection=False)
        self.members.pack(fill="both", expand=True, pady=7)
        actions = ttk.Frame(c)
        actions.pack(fill="x")
        for title, action in (("New Collection", self.new_collection), ("Add Recording", self.add_member),
                              ("Export ZIP", self.export), ("Import ZIP", self.load_zip), ("Refresh", self.refresh)):
            ttk.Button(actions, text=title, command=action).pack(side="left", padx=(0, 4))
        self.dependency_status = tk.StringVar()
        ttk.Label(c, textvariable=self.dependency_status, wraplength=780).pack(anchor="w", pady=(6, 0))
        self.dependency_button = ttk.Button(c, text="Install Collection Packages", command=self.install_collection_packages)
        self.dependency_button.pack(anchor="w", pady=(4, 0))
        ttk.Label(d, text="Choose how your AI app connects.", wraplength=740).pack(anchor="w", pady=(0, 8))
        self.isolation_toggle = ttk.Checkbutton(d, text="Private sandboxes for agents (UUID + token)",
                                                variable=self.private_sandboxes, command=self.set_private_sandboxes)
        if os.name == "posix":
            self.isolation_toggle.pack(anchor="w", pady=(0, 6))
        self.connection_tabs = ttk.Notebook(d)
        self.connection_tabs.pack(fill="both", expand=True)
        local = ttk.Frame(self.connection_tabs, padding=10)
        remote = ttk.Frame(self.connection_tabs, padding=10)
        self.connection_tabs.add(local, text="On this computer")
        self.connection_tabs.add(remote, text="Connect by URL")
        ttk.Label(local, text="Local stdio. No network port is shared.", wraplength=700).pack(anchor="w", pady=(0, 7))
        self.field(local, "Shared local MCP port", self.port)
        self.workspace_summary = ttk.Label(local, wraplength=680)
        self.workspace_summary.pack(anchor="w", pady=5)
        ttk.Label(local, textvariable=self.mcp_status).pack(anchor="w", pady=5)
        self.button(local, "Start Server", self.start)
        self.button(local, "Stop Server", self.stop)
        self.mcp_scope = ttk.Label(local, wraplength=680)
        self.mcp_scope.pack(anchor="w", pady=(12, 2))
        self.describe_mcp_scope()
        self.button(local, "Copy Codex Configuration", self.copy_config)
        self.button(local, "Copy MCP Client JSON", lambda: self.copy_config(False))
        self.http_port = tk.StringVar(value="8787")
        self.http_origin = tk.StringVar()
        self.http_replay = tk.BooleanVar(value=False)
        self.http_status = tk.StringVar(value="Off")
        self.http_url = tk.StringVar()
        ttk.Label(remote, text="Choose this when your AI app asks for a server URL (Streamable HTTP).",
                  wraplength=700).pack(anchor="w", pady=(0, 7))
        self.field(remote, "Local HTTP port", self.http_port)
        self.field(remote, "Tailscale HTTPS address (optional)", self.http_origin)
        ttk.Checkbutton(remote, text="Allow approved replay and screen access",
                        variable=self.http_replay).pack(anchor="w", pady=3)
        controls = ttk.Frame(remote)
        controls.pack(fill="x", pady=6)
        for label, action in (("Start HTTP", self.start_http), ("Stop", self.stop_http),
                              ("Check locally", self.check_http), ("Copy URL", self.copy_http_url),
                              ("Copy token", self.copy_http_token)):
            ttk.Button(controls, text=label, command=action).pack(side="left", padx=(0, 5))
        ttk.Label(remote, textvariable=self.http_status, wraplength=700).pack(anchor="w", pady=5)
        ttk.Label(remote, textvariable=self.http_url, wraplength=700).pack(anchor="w", pady=2)
        ttk.Label(remote, text="For remote access, use private Tailscale Serve. The HTTP connection token changes when the server restarts. Agent sandbox tokens do not.",
                  wraplength=700).pack(anchor="w", pady=(6, 2))
        self.button(remote, "Tailscale setup guide", lambda: webbrowser.open(
            "https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/rpa-sandbox-for-vps/vps/DESKTOP-CONNECT.md"))
        self.engine = tk.StringVar(value=self.config.get("sandbox_engine", "Docker Desktop"))
        self.graphics = tk.StringVar(value=self.config.get("sandbox_graphics", "CPU"))
        ttk.Label(e, text="Active Desktop").pack(anchor="w")
        self.desktop_picker = ttk.Combobox(e, state="readonly")
        self.desktop_picker.pack(fill="x", pady=(2, 10))
        self.desktop_picker.bind("<<ComboboxSelected>>", self.select_desktop)
        ttk.Label(e, text="Desktop Preset").pack(anchor="w")
        preset = ttk.Combobox(e, state="readonly", values=("Ubuntu 24.04 XFCE",), width=35)
        preset.current(0)
        preset.pack(anchor="w", pady=(2, 10))
        ttk.Label(e, text="Install and start Docker Desktop or Podman Desktop before starting a sandbox.",
                  wraplength=660).pack(anchor="w", pady=(0, 8))
        modes = ttk.Frame(e)
        modes.pack(fill="x")
        for label, var, choices in (("Container engine", self.engine, ("Docker Desktop", "Podman Desktop")),
                                    ("Graphics", self.graphics, ("CPU", "Mesa GPU", "NVIDIA GPU"))):
            column = ttk.Frame(modes)
            column.pack(side="left", padx=(0, 18))
            ttk.Label(column, text=label).pack(anchor="w")
            ttk.Combobox(column, state="readonly", textvariable=var, values=choices).pack(anchor="w", pady=(0, 7))
        ttk.Label(e, text="Ubuntu home files are saved under sandbox/volumes in each workspace.").pack(anchor="w", pady=6)
        actions = ttk.Frame(e)
        actions.pack(fill="x", pady=4)
        for label, action in (("Start Sandbox", self.open_sandbox),
                              ("Stop", lambda: self.open_sandbox(stop=True)),
                              ("Open Web UI (noVNC)", lambda: self.open_recorder("web"))):
            ttk.Button(actions, text=label, command=action).pack(side="left", padx=(0, 6))
        self.button(e, "Open 2x2 Multi-View", self.open_multiview)
        self.desktop_status = ttk.Label(e, wraplength=660)
        self.desktop_status.pack(anchor="w", pady=(8, 0))
        self.agent_sandboxes = AgentSandboxes(f, self.prepare_agent_sandbox_command, lambda: not self.busy)
        notebook.bind("<<NotebookTabChanged>>", self.update_agent_sandbox_page)
        self.progress = ttk.Progressbar(shell, mode="indeterminate")
        self.progress.pack(fill="x", pady=(10, 0))
        ttk.Label(shell, textvariable=self.status, wraplength=780).pack(anchor="w", pady=(6, 0))
        self.button(shell, "Open Latest Log", self.open_log)
        self.populate()
        self.root.after(150, self.poll)
        self.root.after(5000, self.refresh_desktops)

    def prepare_agent_sandbox_command(self, *args):
        interpreter = python(self.workspace) if self.ready() else sys.executable
        return partial(sandbox_operator, interpreter, SERVER / "isolated.py", isolated_root(),
                       isolated_engine(self.engine.get()), *args)

    def agent_sandbox_command(self, *args):
        return self.prepare_agent_sandbox_command(*args)()

    def update_agent_sandbox_page(self, event=None):
        if self.notebook.select() == str(self.pages[5]):
            self.agent_sandboxes.refresh()
        else:
            self.agent_sandboxes.hide()

    def field(self, parent, label, variable, chooser=None, *, masked=False):
        ttk.Label(parent, text=label).pack(anchor="w")
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(2, 7))
        ttk.Entry(row, textvariable=variable, show="*" if masked else "", state="readonly" if chooser else "normal").pack(side="left", fill="x", expand=True)
        if chooser:
            ttk.Button(row, text="Browse…", command=chooser).pack(side="left", padx=(5, 0))

    def button(self, parent, title, action):
        ttk.Button(parent, text=title, command=action).pack(anchor="w", pady=3)

    def show_error(self, typ, exc, tb):
        self.status.set(str(exc))
        messagebox.showerror("RPA Sandbox", str(exc), parent=self.root)

    def begin_sandbox(self):
        self.notebook.select(self.pages[4])
        self.open_sandbox()

    def open_log(self):
        logs = [*self.workspace.glob("config/*.log"), *self.workspace.glob("sandbox/*.log")]
        if not logs:
            self.status.set("No logs yet. Start setup or check the desktop connection first.")
            return
        path = max(logs, key=lambda p: p.stat().st_mtime)
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])

    def check_target(self):
        if self.busy:
            return
        self.save()
        target = (self.config["host"], self.config["vnc_port"])
        self.busy = True
        self.status.set("Checking the VNC desktop connection…")
        def run():
            try:
                with socket.create_connection(target, timeout=4) as connection:
                    connection.settimeout(4)
                    banner = b""
                    while len(banner) < 12:
                        chunk = connection.recv(12 - len(banner))
                        if not chunk:
                            break
                        banner += chunk
                    if len(banner) != 12 or not banner.startswith(b"RFB "):
                        raise ValueError("This port is not a VNC desktop. Check the VNC port and try again.")
                self.events.put(("target_ok", target))
            except (OSError, ValueError) as exc:
                self.events.put(("target_error", f"Cannot reach the VNC desktop. Start it in View Sandbox or check the host and port. {exc}"))
        threading.Thread(target=run, daemon=True).start()

    def populate(self):
        profile = read(PROFILE, {})
        self.workspace_picker["values"] = profile.get("workspaces") or [str(self.workspace)]
        self.workspace_picker.set(str(self.workspace))
        self.workspace_summary.configure(text=f"{len(self.workspace_picker['values'])} registered workspace(s). Independent workers and containers; one shared OCR service.")
        self.path.set(str(self.workspace))
        self.engine.set(self.config.get("sandbox_engine", "Docker Desktop"))
        self.graphics.set(self.config.get("sandbox_graphics", "CPU"))
        for variable, key in ((self.host, "host"), (self.vnc_port, "vnc_port"),
                              (self.port, "port"), (self.recordings, "recordings")):
            variable.set(profile.get("mcp_port", self.config[key]) if key == "port" else self.config[key])
        self.refresh()
        owner = environment_workspace(self.workspace)
        self.env_status.configure(text=(f"Ready · shared environment: {owner}" if owner != self.workspace.resolve() else "Ready")
                                  if self.ready() else "Setup required")
        self.refresh_desktops(schedule=False)

    def select_desktop(self, event=None):
        index = self.desktop_picker.current()
        if 0 <= index < len(self.desktop_snapshot):
            self.select_workspace(self.desktop_snapshot[index]["path"])

    def refresh_desktops(self, schedule=True):
        if schedule:
            self.root.after(5000, self.refresh_desktops)
        if self.desktop_refreshing:
            return
        self.remember_password()
        profile = read(PROFILE, {})
        paths = list(profile.get("workspaces") or [])
        if str(self.workspace) not in paths:
            paths.append(str(self.workspace))
        entries = desktop_entries({**profile, "workspaces": paths})
        passwords = dict(self.session_passwords)
        for entry in entries:
            process = self.recorders.get(entry["id"])
            if process is not None and process.poll() is None:
                endpoint = read(Path(entry["path"]) / "config/recorder-endpoint.json", {})
                if (endpoint.get("schema") == "rpa.recorder.endpoint.v1"
                        and Path(endpoint.get("base_dir", "")).resolve() == Path(entry["recordings"]).resolve()
                        and (endpoint.get("host"), endpoint.get("port")) == (entry["host"], entry["port"])):
                    for field in ("web_url", "control_url"):
                        if endpoint.get(field):
                            entry[field] = endpoint[field]
            saved = passwords.get(entry["id"])
            if saved and saved[2] and saved[:2] == (entry["host"], str(entry["port"])):
                entry["password"] = saved[2]
            else:
                # A blank session field means use the managed sandbox's
                # credentials, not an explicit empty-password override.
                entry.pop("password", None)
        self.desktop_refreshing = True
        def probe():
            for entry in entries:
                try:
                    with socket.create_connection((entry["host"], entry["port"]), timeout=0.25):
                        entry["state"] = "Running"
                except OSError:
                    if entry["state"] != "Stopped":
                        entry["state"] = "Offline"
            self.events.put(("desktops", entries))
        threading.Thread(target=probe, daemon=True).start()

    def show_desktops(self, entries):
        self.desktop_snapshot = entries
        labels = [f"#{item['number']} {item['name']} · {item['host']}:{item['port']} ({item['state']})" for item in entries]
        self.desktop_picker.configure(values=labels)
        active = workspace_identifier(self.workspace)
        index = next((i for i, item in enumerate(entries) if item["id"] == active), -1)
        if index >= 0:
            self.desktop_picker.current(index)
        count = sum(item["state"] == "Running" for item in entries)
        self.desktop_status.configure(text=f"{count} desktop(s) reachable. Multi-View shows four desktops per page; select a tile to control it.")
        self.send_multiview_entries()

    def multiview_entries(self):
        # HTTP request threads read this snapshot without calling Tk variables.
        return [dict(item) for item in self.desktop_snapshot]

    def send_multiview_entries(self):
        if self.multiview is not None and self.multiview.poll() is None:
            try:
                self.multiview.stdin.write(json.dumps(self.multiview_entries()) + "\n")
                self.multiview.stdin.flush()
            except (BrokenPipeError, OSError):
                self.status.set("Multi-View disconnected. Open it again to reconnect.")

    def open_multiview(self):
        self.save()
        self.remember_password()
        # Include recent password edits immediately, before the next health poll.
        for entry in self.desktop_snapshot:
            saved = self.session_passwords.get(entry["id"])
            if saved and saved[2] and saved[:2] == (entry["host"], str(entry["port"])):
                entry["password"] = saved[2]
            else:
                # A blank session field means use the managed sandbox's
                # credentials, not an explicit empty-password override.
                entry.pop("password", None)
        if self.multiview is not None and self.multiview.poll() is None:
            self.send_multiview_entries()
            if self.multiview_url:
                webbrowser.open(self.multiview_url)
            return
        if self.multiview is not None:
            for pipe in (self.multiview.stdin, self.multiview.stdout):
                if pipe:
                    pipe.close()
        candidates = [self.workspace, *(Path(item["path"]) for item in self.desktop_snapshot)]
        workspace = next((path for path in candidates if environment_ready(path)), None)
        if workspace is None:
            raise ValueError("Set Up Environment in at least one workspace before opening Multi-View.")
        log = workspace / "config/multiview.log"
        with log.open("a", encoding="utf-8") as stream:
            self.multiview = subprocess.Popen(
                [python(workspace), SERVER / "multiview.py", "--catalog-stdin"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stream,
                text=True, encoding="utf-8", env=environment(workspace, settings(workspace)),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        process = self.multiview
        self.multiview_url = ""
        self.send_multiview_entries()
        self.status.set("Opening 2x2 Multi-View. Use Previous and Next to see more desktops.")
        def ready():
            try:
                response = json.loads(process.stdout.readline())
                url = response["url"]
                if not isinstance(url, str) or not url:
                    raise ValueError("Missing Multi-View address")
                self.events.put(("multiview_ready", (process, url)))
            except (OSError, ValueError, KeyError, TypeError):
                # A failed handshake must not leave a live, URL-less service that
                # makes every later button press return without retrying.
                try:
                    if process.poll() is None:
                        process.terminate()
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=2)
                except OSError:
                    pass
                finally:
                    for pipe in (process.stdin, process.stdout):
                        if pipe:
                            try:
                                pipe.close()
                            except OSError:
                                pass
                    self.events.put(("multiview_error", (process, f"Multi-View could not start. Click Open 2x2 Multi-View to retry. See {log}")))
        threading.Thread(target=ready, daemon=True).start()

    def ready(self):
        return environment_ready(self.workspace)

    def reuse_environment(self):
        self.editable()
        source = filedialog.askdirectory(title="Choose a workspace whose environment is already Ready",
                                         initialdir=self.workspace.parent)
        if not source:
            return
        owner = environment_workspace(Path(source))
        if owner == self.workspace.resolve():
            raise ValueError("Choose another workspace with a ready environment.")
        if not environment_ready(owner):
            raise ValueError("That workspace is not Ready. Complete Set Up Environment there first.")
        previous = self.config
        self.config = {**self.config, "environment_workspace": str(owner)}
        try:
            self.save()
        except Exception:
            self.config = previous
            raise
        self.env_status.configure(text=f"Ready · shared environment: {owner}")
        self.status.set("Python and OCR reuse the selected environment. Recordings and sandbox files remain in this workspace.")

    def require_ready(self):
        if not self.ready() or self.busy:
            self.notebook.select(self.pages[0])
            raise ValueError("Set up Python and OCR in Environment first, or choose Start with Ubuntu Sandbox. Wait for any current setup to finish.")

    @property
    def recorder(self):
        return self.recorders.get(workspace_identifier(self.workspace))

    def editable(self):
        if self.http_server:
            raise ValueError("Stop HTTP before changing this workspace.")
        if self.busy or (self.recorder and self.recorder.poll() is None):
            raise ValueError("Wait for setup and close this workspace recorder before changing its settings.")

    def choose_workspace(self):
        if self.busy:
            raise ValueError("Wait for setup to finish before changing workspace.")
        path = filedialog.askdirectory(title="Choose a workspace folder", initialdir=self.workspace.parent)
        if path:
            self.select_workspace(path)

    def remember_password(self):
        key = workspace_identifier(self.workspace)
        self.session_passwords[key] = (self.host.get().strip(), self.vnc_port.get(), self.vnc_password.get())

    def select_workspace(self, path):
        if self.http_server:
            raise ValueError("Stop HTTP before selecting another workspace.")
        if self.busy:
            raise ValueError("Wait for setup to finish before changing workspace.")
        self.remember_password()
        self.workspace = Path(path).resolve()
        select(self.workspace)
        self.config = settings(self.workspace)
        saved = self.session_passwords.get(workspace_identifier(self.workspace))
        self.populate()
        if saved and saved[:2] == (self.host.get().strip(), self.vnc_port.get()):
            self.vnc_password.set(saved[2])
            self.remember_password()
        self.save()
        self.status.set("Workspace selected. Existing agent sessions keep their own workspace; reconnect to see newly registered folders.")

    def choose_recordings(self):
        self.editable()
        path = filedialog.askdirectory(title="Choose a recordings and collections folder")
        if path:
            self.recordings.set(path)
            self.save()
            self.refresh()

    def save(self):
        host = self.host.get().strip()
        try:
            ports = (int(self.port.get()), int(self.vnc_port.get()))
        except ValueError as exc:
            raise ValueError("MCP port and VNC port must be whole numbers between 1 and 65535.") from exc
        if not host or any(p < 1 or p > 65535 for p in ports):
            raise ValueError("Enter a VNC host and port numbers from 1 to 65535.")
        profile = read(PROFILE, {})
        if self.gateway and ports[0] != profile.get("mcp_port", self.config["port"]):
            raise ValueError("Stop the server before changing the shared MCP port.")
        new = dict(recordings=self.recordings.get(), port=ports[0], host=host, vnc_port=ports[1],
                   sandbox_engine=self.engine.get(), sandbox_graphics=self.graphics.get())
        if self.config.get("environment_workspace"):
            new["environment_workspace"] = self.config["environment_workspace"]
        if self.config != new:
            self.editable()
            self.target_checked = None
        Path(new["recordings"]).mkdir(parents=True, exist_ok=True)
        write(self.workspace / "config/desktop.json", new)
        profile = select(self.workspace)
        profile["mcp_port"] = ports[0]
        write(PROFILE, profile)
        self.config = new
        self.status.set("Settings saved.")

    def prepare(self):
        self.editable()
        self.save()
        self.busy = True
        self.env_status.configure(text="Setting up…")
        def run():
            try:
                install(self.workspace, self.config, lambda msg: self.events.put(("progress", msg)))
                self.events.put(("done", "The virtual environment and OCR are ready."))
            except Exception as exc:
                self.events.put(("failed", str(exc)))
        threading.Thread(target=run, daemon=True).start()

    def open_sandbox(self, stop=False):
        if self.busy:
            return
        # Check before a potentially long image build, not after the target changes.
        self.editable()
        if not stop:
            self.save()
        engine = "docker" if self.engine.get() == "Docker Desktop" else "podman"
        mode = {"CPU": "cpu", "Mesa GPU": "mesa", "NVIDIA GPU": "nvidia"}[self.graphics.get()]
        self._sandbox_selection = (self.engine.get(), self.graphics.get())
        self.busy = True
        self.status.set("Stopping Ubuntu…" if stop else f"Preparing Ubuntu XFCE. Log: {self.workspace / 'sandbox' / (engine + '-' + mode + '.log')}")
        def run():
            try:
                if not stop and not self.ready():
                    install(self.workspace, self.config, lambda msg: self.events.put(("progress", msg)))
                result = compose(self.workspace, mode, stop, engine=engine)
                self.events.put(("sandbox", result))
            except Exception as exc:
                self.events.put(("sandbox_error", str(exc)))
        threading.Thread(target=run, daemon=True).start()

    def open_recorder(self, view="gui"):
        if self.http_server and self.http_server.replay:
            raise ValueError("Stop HTTP replay access before opening the recorder.")
        self.require_ready()
        self.save()
        if not self.vnc_password.get():
            state = read(self.workspace / "config/sandbox.json", {})
            if state.get("status") == "running" and (state.get("host"), state.get("port")) == (self.config["host"], self.config["vnc_port"]):
                from sandbox_runtime import connection_info
                self.vnc_password.set(connection_info(self.workspace)["password"])
        self.remember_password()
        key = workspace_identifier(self.workspace)
        if self.recorder is None or self.recorder.poll() is not None:
            endpoint_file = self.workspace / "config/recorder-endpoint.json"
            endpoint_file.unlink(missing_ok=True)
            # The Windows launcher uses pythonw, whose inherited console handles
            # cannot reliably carry recorder diagnostics. Keep a real log handle.
            with (self.workspace / "config/recorder.log").open("a", encoding="utf-8") as stream:
                self.recorders[key] = subprocess.Popen([
                    python(self.workspace), SERVER / "gui_recorder-v7.py", "--gui", "--desktop-controls",
                    "--endpoint-file", str(endpoint_file),
                    "--base-dir", self.config["recordings"], "--host", self.config["host"],
                    "--port", str(self.config["vnc_port"])], stdin=subprocess.PIPE, text=True, encoding="utf-8",
                    stdout=stream, stderr=subprocess.STDOUT,
                    env=environment(self.workspace, self.config))
        command = {"view": view, "password": self.vnc_password.get()}
        self.recorder.stdin.write(json.dumps(command) + "\n")
        self.recorder.stdin.flush()
        self.status.set("Opening the web UI…" if view == "web" else "Opening the recorder GUI…")

    def refresh(self, selected=None):
        self.collections = list_collections(self.recordings.get())
        labels = [f"{'▣' if c.get('has_custom_icon') else ICON_GLYPHS[c.get('icon', DEFAULT_ICON)]}"
                  f"  {c['title']}  ({len(c['workflows'])})" for c in self.collections]
        self.collection.configure(values=labels)
        if labels:
            self.collection.current(next((i for i, c in enumerate(self.collections) if c["id"] == selected), 0))
        else:
            self.collection.set("")
        self.show_members()

    def current(self):
        idx = self.collection.current()
        if idx < 0:
            raise ValueError("Select a collection first.")
        return self.collections[idx]

    def show_members(self):
        self.members.delete(0, "end")
        collection = self.current() if self.collection.current() >= 0 else None
        if collection:
            self.collection_icon.current(COLLECTION_ICONS.index(collection.get("icon", DEFAULT_ICON)))
            self.collection_icon.configure(state="disabled" if self.busy or collection.get("has_custom_icon") else "readonly")
            for item in collection["recordings"]:
                self.members.insert("end", f"{item['title']}  ·  {item['workflow']}")
        else:
            self.collection_icon.set("")
            self.collection_icon.configure(state="disabled")
        self.show_collection_icon(collection)
        if hasattr(self, "dependency_status"):
            requirements = self.collection_requirements()
            self.dependency_status.set("This collection declares extra packages. Install them here if they are not already in this environment."
                                       if requirements else "This collection does not declare extra Python packages.")
            self.dependency_button.configure(state="normal" if requirements and not self.busy else "disabled")

    def show_collection_icon(self, collection):
        has_image = bool(collection and collection.get("has_custom_icon"))
        self.choose_icon_button.configure(state="normal" if collection and not self.busy else "disabled")
        self.remove_icon_button.configure(state="normal" if has_image and not self.busy else "disabled")
        self.collection_image.configure(image="", text="No custom icon")
        self.collection_icon_preview = None
        if has_image:
            png = get_collection_icon_image(self.recordings.get(), collection["id"])
            if png:
                try:
                    self.collection_icon_preview = tk.PhotoImage(data=portable_icon(png), format="png").subsample(2)
                except tk.TclError:
                    return
                self.collection_image.configure(image=self.collection_icon_preview, text="")

    def choose_collection_icon(self):
        if self.busy:
            return
        collection = self.current()
        source = filedialog.askopenfilename(parent=self.root, title="Choose a collection icon",
            filetypes=[("Images", ("*.png", "*.jpg", "*.jpeg", "*.gif")), ("All files", "*")])
        if source:
            png = load_collection_icon(source, interpreter=python(self.workspace))
            set_collection_icon_image(self.recordings.get(), collection["id"], png)
            self.refresh(collection["id"])
            self.status.set("Custom collection icon saved.")

    def remove_collection_icon(self):
        if self.busy:
            return
        collection = self.current()
        set_collection_icon_image(self.recordings.get(), collection["id"], None)
        self.refresh(collection["id"])
        self.status.set("Custom collection icon removed.")

    def change_collection_icon(self, event=None):
        index = self.collection_icon.current()
        if index < 0 or self.busy:
            return
        identifier = self.current()["id"]
        set_collection_icon(self.recordings.get(), identifier, COLLECTION_ICONS[index])
        self.refresh(identifier)
        self.status.set("Collection icon saved.")

    def collection_requirements(self):
        if self.collection.current() < 0:
            return None
        path = Path(self.recordings.get()) / ".collection-requirements" / (self.current()["id"] + ".txt")
        return path if path.is_file() else None

    def install_collection_packages(self):
        if self.gateway:
            raise ValueError("Stop the server in MCP Server before installing packages in its Python environment.")
        self.editable()
        self.require_ready()
        requirements = self.collection_requirements()
        if not requirements:
            return
        self.busy = True
        self.status.set("Installing the selected collection's extra packages…")
        def run():
            log = self.workspace / "config/collection-packages.log"
            try:
                with log.open("w", encoding="utf-8") as stream:
                    result = subprocess.run([python(self.workspace), "-m", "pip", "install", "-r", requirements],
                                            env=environment(self.workspace, self.config), stdout=stream, stderr=subprocess.STDOUT)
                if result.returncode:
                    raise RuntimeError("Collection package installation failed. Open Latest Log for the package error, then try again.")
                self.events.put(("packages_done", "Collection packages installed. Open the Web UI to run a workflow."))
            except Exception as exc:
                self.events.put(("packages_error", str(exc)))
        threading.Thread(target=run, daemon=True).start()

    def new_collection(self):
        title = simpledialog.askstring("New Collection", "Collection name", parent=self.root)
        if title:
            self.save()
            self.refresh(create_collection(self.recordings.get(), title)["id"])

    def add_member(self):
        collection = self.current()
        folder = filedialog.askdirectory(title="Choose a timestamped recording folder", initialdir=self.recordings.get())
        if folder:
            path = Path(folder).resolve()
            if path.parent != Path(self.recordings.get()).resolve() or not WORKFLOW_ID.fullmatch(path.name):
                raise ValueError("Choose a recording inside the current recordings folder.")
            set_member(self.recordings.get(), collection["id"], path.name, "add")
            self.refresh(collection["id"])

    def export(self):
        collection = self.current()
        dest = filedialog.asksaveasfilename(defaultextension=".zip", initialfile=collection["id"] + ".zip")
        if dest:
            export_collection(self.recordings.get(), collection["id"], dest)
            self.status.set(f"Exported collection to {dest}")

    def load_zip(self):
        source = filedialog.askopenfilename(title="Import a collection", initialdir=HERE / "collections",
                                            filetypes=[("Collection ZIP", "*.zip")])
        if source:
            self.import_archive(source)

    def load_sample(self):
        self.import_archive(HERE / "collections" / (self.sample.get() + ".zip"))

    def import_archive(self, source):
        self.save()
        title = import_collection(self.recordings.get(), source, icon_interpreter=python(self.workspace))
        self.refresh()
        for index, collection in enumerate(self.collections):
            if collection["title"] == title:
                self.collection.current(index)
                self.show_members()
                break
        self.status.set(f"Imported {title}. " + ("Install Collection Packages before the first run."
                        if self.collection_requirements() else "Open the Web UI and choose a script to replay."))

    def describe_mcp_scope(self):
        self.mcp_scope.configure(text=(
            "Agents create a private sandbox once and save its UUID and token in their own secret store. "
            "Keep these credentials private and reuse them after reconnecting."
            if self.private_sandboxes.get() else
            "Personal mode: only connect trusted clients that may access your registered workspaces. "
            "Reconnect after adding workspaces."
        ))

    def set_private_sandboxes(self):
        profile = read(PROFILE, {})
        profile["mcp_mode"] = "isolated" if self.private_sandboxes.get() else "workspace"
        write(PROFILE, profile)
        self.describe_mcp_scope()

    def start_http(self):
        if self.http_server:
            return
        if self.gateway:
            raise ValueError("Stop the local stdio server before starting HTTP.")
        self.editable()
        replay = self.http_replay.get()
        private = self.private_sandboxes.get()
        if replay or private:
            self.require_ready()
        from http_connection import DesktopHTTP
        self.save()
        interpreter = python(self.workspace) if replay or private else Path(sys.executable)
        env = {"RPA_VNC_HOST": self.config["host"], "RPA_VNC_PORT": str(self.config["vnc_port"])}
        if self.vnc_password.get():
            env["VNC_PASSWORD"] = self.vnc_password.get()
        self.http_server = DesktopHTTP(port=int(self.http_port.get()), remote_url=self.http_origin.get(),
            workspace=self.workspace.resolve(), recordings=Path(self.config["recordings"]).resolve(),
            python=interpreter, server=SERVER / "server.py", env=env, replay=replay,
            isolated_root=isolated_root() if private else None,
            isolated_engine=isolated_engine(self.engine.get()) if private else "docker")
        self.isolation_toggle.state(["disabled"])
        self.http_url.set(self.http_server.url)
        self.http_status.set(f"Running · localhost:{self.http_server.port} · "+
                             (("private sandboxes" + (" · replay enabled" if replay else ""))
                              if private else ("replay enabled" if replay else "discovery only")))

    def stop_http(self):
        server = self.http_server
        self.http_server = None
        if server:
            server.close()
        if not self.gateway:
            self.isolation_toggle.state(["!disabled"])
        self.http_status.set("Off")
        self.http_url.set("")

    def check_http(self):
        server = self.http_server
        if not server:
            raise ValueError("Start HTTP before checking the connection.")
        self.http_status.set("Checking locally…")
        def run():
            try:
                message = f"Local HTTP check passed · {server.check()} tools · no workflow executed"
            except (ValueError, OSError, KeyError, TypeError) as error:
                message = f"Local HTTP check failed: {error}"
            self.events.put(("http_check", (server, message)))
        threading.Thread(target=run, daemon=True).start()

    def copy_http_value(self, field):
        if not self.http_server:
            raise ValueError("Start HTTP before copying connection details.")
        self.root.clipboard_clear()
        self.root.clipboard_append(getattr(self.http_server, field))
        self.status.set("URL copied." if field == "url" else "Token copied. Paste only into your client's private authentication field.")

    def copy_http_url(self):
        self.copy_http_value("url")

    def copy_http_token(self):
        self.copy_http_value("token")

    def start(self):
        if self.http_server:
            raise ValueError("Stop HTTP before starting local stdio.")
        if self.gateway:
            return
        self.require_ready()
        self.save()
        log = self.workspace / "config/mcp.log"
        env = environment(self.workspace, self.config)
        private = self.private_sandboxes.get()
        profile = read(PROFILE, {})
        profile["mcp_mode"] = "isolated" if private else "workspace"
        if private:
            isolated_root()
            profile["mcp_isolated_engine"] = isolated_engine(self.engine.get())
            if "mcp_isolated_token" not in profile:
                profile["mcp_isolated_token"] = secrets.token_hex(32)
        elif self.vnc_password.get():
            env["RPA_SESSION_VNC_PASSWORD"] = self.vnc_password.get()
        write(PROFILE, profile)
        with log.open("w", encoding="utf-8") as stream:
            self.gateway = subprocess.Popen([python(self.workspace), HERE / "gateway.py"],
                env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stream)
        process = self.gateway
        self.mcp_status.set("Starting…")
        self.isolation_toggle.state(["disabled"])
        def wait_ready():
            if process.stdout.readline().strip() == b"READY":
                self.events.put(("ready", process))
        threading.Thread(target=wait_ready, daemon=True).start()

    def stop(self):
        if self.gateway:
            self.gateway.stdin.close()
            try:
                self.gateway.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.gateway.kill()
                self.gateway.wait()
            self.gateway.stdout.close()
            self.gateway = None
        if not self.http_server:
            self.isolation_toggle.state(["!disabled"])
        self.mcp_status.set("Off")

    def copy_config(self, codex=True):
        command, *args = [*launcher_command(), "--mcp"]
        name = "rpa_sandbox_private" if self.private_sandboxes.get() else "rpa_sandbox"
        env = {"RPA_DESKTOP_PROFILE": str(PROFILE)}
        if self.private_sandboxes.get():
            env["RPA_DESKTOP_MCP_MODE"] = "isolated"
        if codex:
            text = f"[mcp_servers.{name}]" + "\ncommand = " + json.dumps(command, ensure_ascii=False)
            text += "\nargs = " + json.dumps(args, ensure_ascii=False)
            text += f"\n[mcp_servers.{name}.env]"
            text += "".join(f"\n{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in env.items())
        else:
            text = json.dumps({"mcpServers": {name.replace("_", "-"): {
                "command": command, "args": args, "env": env}}}, indent=2, ensure_ascii=False)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status.set(
            "Private MCP configuration copied. Each agent should save and reuse its own sandbox credentials."
            if self.private_sandboxes.get() else
            "Shared MCP configuration copied. Agents can list, attach, or explicitly target registered workspaces."
        )

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "multiview_ready":
                process, url = value
                if process is self.multiview:
                    self.multiview_url = url
                    webbrowser.open(url)
                continue
            if kind == "multiview_error":
                process, message = value
                if self.multiview is process:
                    self.multiview = None
                    self.multiview_url = ""
                    self.status.set(message)
                continue
            if kind == "desktops":
                self.desktop_refreshing = False
                self.show_desktops(value)
                continue
            if kind in ("target_ok", "target_error", "packages_done", "packages_error"):
                self.busy = False
                if kind == "target_ok":
                    self.target_checked = value
                    self.status.set("VNC desktop found. Open the Web UI to connect and choose a workflow.")
                else:
                    self.status.set(value)
                self.show_members()
                continue
            if kind in ("sandbox", "sandbox_error"):
                self.busy = False
                self.engine.set(self._sandbox_selection[0])
                self.graphics.set(self._sandbox_selection[1])
                self.env_status.configure(text="Ready" if self.ready() else "Setup required")
                if kind == "sandbox_error":
                    self.status.set(value)
                elif value is None:
                    self.status.set("Ubuntu desktop stopped. Workspace files are available for the next start.")
                else:
                    host, port, password = value
                    try:
                        if (host, port) != (self.config["host"], self.config["vnc_port"]):
                            self.editable()
                        self.host.set(host)
                        self.vnc_port.set(str(port))
                        self.vnc_password.set(password)
                        self.open_recorder("web")
                        self.target_checked = (host, port)
                        self.status.set("Ubuntu desktop is ready. Import an example in Collections, then choose its script in the Web UI.")
                    except (OSError, ValueError) as exc:
                        self.status.set(f"Ubuntu is ready on {host}:{port}. {exc}")
                continue
            if kind == "http_check":
                server, message = value
                if server is self.http_server:
                    self.http_status.set(message)
                continue
            if kind == "ready":
                if self.gateway is value:
                    self.mcp_status.set(f"Listening on 127.0.0.1:{self.config['port']}")
            else:
                self.status.set(value)
                if kind in ("done", "failed"):
                    self.busy = False
                    self.env_status.configure(text="Ready" if kind == "done" else "Check the setup log.")
                    if kind == "done" and self.include_sandbox.get():
                        self.open_sandbox()
        if self.gateway and self.gateway.poll() is not None:
            self.stop()
            self.status.set(f"MCP server stopped unexpectedly. See {self.workspace / 'config/mcp.log'}")
        for key, process in list(self.recorders.items()):
            if process.poll() is not None:
                if process.stdin:
                    process.stdin.close()
                del self.recorders[key]
                entry = next((item for item in self.desktop_snapshot if item["id"] == key), None)
                name = entry["name"] if entry else key
                self.status.set(f"Recorder for {name} exited with code {process.returncode}.")
                if key == workspace_identifier(self.workspace):
                    self.refresh()
        progressing = getattr(self, "_progressing", False)
        if self.busy != progressing:
            self.progress.start(12) if self.busy else self.progress.stop()
            self._progressing = self.busy
        if self.busy:
            guidance = "Working… Keep this window open. Open Latest Log to see setup progress."
        elif not self.ready():
            guidance = "Next: choose Start with Ubuntu Sandbox, or Set Up Environment for an existing VNC desktop."
        elif self.gateway:
            guidance = "MCP server is running. Keep Welcome open while your AI agent is connected. Stop the server before changing the desktop connection."
        elif self.target_checked != (self.config["host"], self.config["vnc_port"]):
            guidance = "Next: start your desktop in View Sandbox, or Check Connection in Recordings."
        elif not self.collections:
            guidance = "Next: import a bundled example or a collection ZIP in Collections."
        else:
            guidance = "Ready: open the Web UI, choose a workflow, and fill in its inputs. MCP Server is optional for AI agents."
        self.next_step.set(guidance)
        self.root.after(150, self.poll)

    def close(self):
        if self.busy:
            self.status.set("Wait for setup to finish before closing the window.")
            return
        if self.agent_sandboxes.disposing:
            self.status.set("Wait for the agent sandbox disposal to finish before closing the window.")
            return
        self.agent_sandboxes.close()
        self.stop()
        self.stop_http()
        if self.multiview:
            self.multiview.stdin.close()
            try:
                self.multiview.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.multiview.terminate()
            if self.multiview.stdout:
                self.multiview.stdout.close()
        for process in self.recorders.values():
            if process.stdin:
                process.stdin.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Welcome(root)
    root.mainloop()
