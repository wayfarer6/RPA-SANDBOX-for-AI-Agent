"""The desktop Welcome window and Codex stdio entry point."""
from functools import partial
import json
import os
from pathlib import Path
import queue
import secrets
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
from activity import engine_state, history, vnc_banner
from agent_sandboxes import AgentSandboxes, operator as sandbox_operator
from archives import export_collection, import_collection
from collection_icons import from_file as load_collection_icon, portable as portable_icon
from collection_store import (COLLECTION_ICONS, DEFAULT_ICON, WORKFLOW_ID, create_collection,
                              get_collection_icon_image, list_collections, set_collection_icon,
                              set_collection_icon_image, set_member)


ICON_GLYPHS = {"folder": "📁", "document": "📄", "spreadsheet": "📊", "mail": "✉",
               "calendar": "📅", "browser": "🌐", "automation": "⚙", "juice": "🧃", "bank": "🏦"}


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
        root.geometry("1120x760")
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
        self.diag_running = False
        self.checked_desktops = {}
        self.history_revision = 0
        self.busy = False
        self.target_checked = None
        self.next_step = tk.StringVar()
        self.events = queue.Queue()
        self.status = tk.StringVar(value="Choose Create Sandbox or Connect Existing Desktop to get started.")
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
        self.install_styles()
        body = ttk.Frame(shell)
        body.pack(fill="both", expand=True)
        nav = ttk.Frame(body, padding=(3, 5, 10, 5), style="Nav.TFrame", width=154)
        nav.pack(side="left", fill="y", padx=(0, 12))
        ttk.Label(nav, text="RPA Sandbox", image=self.header_icon, compound="left",
                  style="Brand.TLabel").pack(anchor="w", pady=(5, 22))
        notebook = self.notebook = ttk.Notebook(body, style="Shell.TNotebook")
        notebook.pack(side="left", fill="both", expand=True)
        self.pages = []
        for title in ("Settings & Diagnostics", "Desktop Connection", "Workflows", "Agent Connection",
                      "Sandboxes", "Private Agent Sandboxes", "Home", "Run History", "Quick Start"):
            page = ttk.Frame(notebook, padding=(16, 12))
            notebook.add(page, text=title)
            self.pages.append(page)
        self.settings_page, old_connection, c, d, e, f, home, runs, quick = self.pages
        self.nav_choice = tk.IntVar(value=6)
        self.nav = nav
        for text, index in (("Home", 6), ("Sandboxes", 4), ("Workflows", 2), ("Run History", 7),
                            ("Agent Connection", 3), ("Settings & Diagnostics", 0)):
            ttk.Radiobutton(nav, text=text, variable=self.nav_choice, value=index,
                            command=lambda i=index: self.navigate(i), style="Nav.TRadiobutton").pack(
                                side="bottom" if index == 0 else "top", fill="x", pady=3)
        self.build_home(home)
        self.build_history(runs)
        self.heading(self.settings_page, "Settings & Diagnostics",
                     "Choose a workspace. Checks report status without changing its settings.")
        self.settings_tabs = ttk.Notebook(self.settings_page)
        self.settings_tabs.pack(fill="both", expand=True)
        a = ttk.Frame(self.settings_tabs, padding=12)
        b = self.connection_settings = ttk.Frame(self.settings_tabs, padding=12)
        diagnostics = ttk.Frame(self.settings_tabs, padding=12)
        for tab, label in ((a, "General"), (b, "Advanced"), (diagnostics, "Diagnostics")):
            self.settings_tabs.add(tab, text=label)
        self.build_diagnostics(diagnostics)
        self.heading(c, "Workflows", "Organize recordings into collections. Import a ZIP or try a bundled example.")
        self.heading(d, "Agent Connection", "Optional. Choose a local app or connect using a server URL.")
        self.heading(e, "Sandboxes", "Open an existing desktop, start a local sandbox, or manage private agent sandboxes.")
        self.heading(f, "Private Agent Sandboxes", "Manage sandboxes and access credentials created for agents.")
        self.button(f, "Back to Sandboxes", lambda: self.navigate(4))
        self.heading(old_connection, "Desktop Connection", "Connection settings have moved to Settings & Diagnostics.")
        self.button(old_connection, "Edit Desktop Connection", self.edit_connection)
        ttk.Label(a, text="Personal workspaces · shared OCR").pack(anchor="w")
        self.workspace_picker = ttk.Combobox(a, state="readonly", width=80)
        self.workspace_picker.pack(fill="x", pady=(2, 5))
        self.workspace_picker.bind("<<ComboboxSelected>>", lambda event: self.select_workspace(self.workspace_picker.get()))
        self.field(a, "Workspace folder", self.path, self.choose_workspace)
        self.field(a, "Recordings folder", self.recordings, self.choose_recordings)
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
        self.python_location = tk.StringVar()
        ttk.Label(b, textvariable=self.python_location, wraplength=525).pack(anchor="w", pady=(0, 5))
        self.button(b, "Reuse Ready Python Environment…", self.reuse_environment)
        ttk.Label(b, text="OCR prepares English and Korean models on supported systems.").pack(anchor="w", pady=(3, 10))
        self.field(b, "VNC host", self.host)
        self.field(b, "VNC port", self.vnc_port)
        self.field(b, "VNC password (optional, this session only)", self.vnc_password, masked=True)
        ttk.Label(b, text="Managed sandboxes fill in the connection automatically. Enter a VNC address only for an existing desktop.",
                  wraplength=780).pack(anchor="w", pady=(0, 5))
        actions = ttk.Frame(b)
        actions.pack(anchor="w", pady=(6, 0))
        for label, action in (("Save Settings", self.save), ("Save and Test", self.check_target), ("Open Recorder GUI", self.open_recorder),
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
        from workflow_collections import install as install_collection_controls
        self.collection_controls = install_collection_controls(self, c)
        actions = ttk.Frame(c)
        actions.pack(fill="x")
        for title, action in (("New Collection", self.collection_controls.new),
                              ("Export ZIP", self.export), ("Import ZIP", self.load_zip), ("Refresh", self.refresh)):
            ttk.Button(actions, text=title, command=action).pack(side="left", padx=(0, 4))
        self.dependency_status = tk.StringVar()
        ttk.Label(c, textvariable=self.dependency_status, wraplength=780).pack(anchor="w", pady=(6, 0))
        self.dependency_button = ttk.Button(c, text="Install Collection Packages", command=self.install_collection_packages)
        self.dependency_button.pack(anchor="w", pady=(4, 0))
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
        local_options = ttk.Frame(local)
        self.disclosure(local, "Local Server Options", local_options)
        self.field(local_options, "Shared local MCP port", self.port)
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
        remote_options = ttk.Frame(remote)
        self.disclosure(remote, "Advanced URL Options", remote_options)
        self.field(remote_options, "Local HTTP port", self.http_port)
        self.field(remote_options, "Tailscale HTTPS address (optional)", self.http_origin)
        ttk.Checkbutton(remote, text="Allow approved replay and screen access",
                        variable=self.http_replay).pack(anchor="w", pady=3)
        controls = ttk.Frame(remote)
        controls.pack(fill="x", pady=6)
        for label, action in (("Start HTTP", self.start_http), ("Stop", self.stop_http),
                              ("Check Locally", self.check_http), ("Copy URL", self.copy_http_url),
                              ("Copy HTTP Token", self.copy_http_token)):
            ttk.Button(controls, text=label, command=action).pack(side="left", padx=(0, 5))
        ttk.Label(remote, textvariable=self.http_status, wraplength=620).pack(anchor="w", pady=5)
        ttk.Label(remote, text="External AI app: verify the tool list in the client. A local check does not verify remote access.",
                  wraplength=510, style="Muted.TLabel").pack(anchor="w", pady=(0, 4))
        ttk.Label(remote, textvariable=self.http_url, wraplength=700).pack(anchor="w", pady=2)
        ttk.Label(remote, text="For remote access, use private Tailscale Serve. The HTTP connection token changes when the server restarts. Agent sandbox tokens do not.",
                  wraplength=700).pack(anchor="w", pady=(6, 2))
        self.button(remote, "Tailscale setup guide", lambda: webbrowser.open(
            "https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/rpa-sandbox-for-vps/vps/DESKTOP-CONNECT.md"))
        self.engine = tk.StringVar(value=self.config.get("sandbox_engine", "Docker Desktop"))
        self.graphics = tk.StringVar(value=self.config.get("sandbox_graphics", "CPU"))
        general_engine = ttk.Frame(a)
        general_engine.pack(fill="x", pady=(8, 0))
        ttk.Label(general_engine, text="Container engine").pack(side="left", padx=(0, 6))
        ttk.Combobox(general_engine, state="readonly", width=19, textvariable=self.engine,
                     values=("Docker Desktop", "Podman Desktop")).pack(side="left", padx=(0, 6))
        ttk.Button(general_engine, text="Save Settings", command=self.save).pack(side="left")
        desktop_actions = ttk.Frame(e)
        desktop_actions.pack(fill="x", pady=(0, 9))
        if os.name == "posix":
            ttk.Button(desktop_actions, text="Private Agent Sandboxes", command=lambda: self.navigate(5)).pack(side="left", padx=(0, 6))
        ttk.Button(desktop_actions, text="Edit Existing Connection", command=self.edit_connection).pack(side="left", padx=(0, 6))
        ttk.Button(desktop_actions, text="Add Workspace…", command=self.choose_workspace).pack(side="left")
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
                              ("Open Desktop", lambda: self.open_recorder("web"))):
            ttk.Button(actions, text=label, command=action).pack(side="left", padx=(0, 6))
        self.button(e, "Open 2x2 Multi-View", self.open_multiview)
        self.desktop_status = ttk.Label(e, wraplength=660)
        self.desktop_status.pack(anchor="w", pady=(8, 0))
        self.build_quick_start(quick)
        self.agent_sandboxes = AgentSandboxes(f, self.prepare_agent_sandbox_command, lambda: not self.busy)
        notebook.bind("<<NotebookTabChanged>>", self.update_agent_sandbox_page)
        self.progress = ttk.Progressbar(shell, mode="indeterminate")
        self.progress.pack(fill="x", pady=(10, 0))
        footer = ttk.Frame(shell)
        footer.pack(fill="x")
        ttk.Label(footer, textvariable=self.status, wraplength=650, style="Muted.TLabel").pack(side="left", fill="x", expand=True)
        ttk.Button(footer, text="Open Latest Log", command=self.open_log).pack(side="right", padx=(8, 0))
        self.navigate(6)
        self.populate()
        self.refresh_history()
        self.root.after(150, self.poll)
        self.root.after(5000, self.refresh_desktops)

    def install_styles(self):
        style = ttk.Style(self.root)
        style.layout("Shell.TNotebook.Tab", [])
        style.configure("Shell.TNotebook", borderwidth=0, tabmargins=0)
        style.configure("Nav.TFrame", padding=4)
        style.configure("Brand.TLabel", font=("TkDefaultFont", 15, "bold"))
        style.configure("Headline.TLabel", font=("TkDefaultFont", 22, "bold"))
        style.configure("Muted.TLabel", foreground="#64748b" if sys.platform != "darwin" else "#718096")
        style.configure("Nav.TRadiobutton", padding=(8, 7))
        # Use native focus, button and entry rendering across OSes; only the shell hides tab chrome.

    def heading(self, parent, name, description):
        ttk.Label(parent, text=name, style="Headline.TLabel").pack(anchor="w")
        ttk.Label(parent, text=description, wraplength=545, style="Muted.TLabel").pack(anchor="w", pady=(3, 12))

    def disclosure(self, parent, label, panel):
        block = ttk.Frame(parent)
        block.pack(fill="x")
        shown = tk.BooleanVar(value=False)
        def toggle():
            panel.pack(after=block, fill="x", pady=(4, 6)) if shown.get() else panel.pack_forget()
        ttk.Checkbutton(block, text=label, variable=shown, command=toggle).pack(anchor="w")

    def navigate(self, index):
        if hasattr(self, "nav_choice"):
            self.nav_choice.set({5: 4, 8: 6}.get(index, index))
        self.notebook.select(self.pages[index])

    def edit_connection(self):
        self.navigate(0)
        self.settings_tabs.select(self.connection_settings)

    def build_home(self, parent):
        self.heading(parent, "Home", "Open a desktop, capture a workflow, or pick up where you left off.")
        self.home_workspace = tk.StringVar()
        ttk.Label(parent, textvariable=self.home_workspace, style="Muted.TLabel").pack(anchor="w", pady=(0, 6))
        self.button(parent, "Quick Start", lambda: self.navigate(8))
        self.home_actions = ttk.Frame(parent)
        self.home_actions.pack(fill="both", expand=True)
        self.home_summary = ()
        self.home_recent = tk.StringVar(value="No runs loaded yet.")
        ttk.Label(parent, text="Recent Runs", font=("TkDefaultFont", 13, "bold")).pack(anchor="w")
        ttk.Label(parent, textvariable=self.home_recent, wraplength=515).pack(anchor="w", pady=(3, 4))
        self.button(parent, "View Run History", lambda: self.navigate(7))

    def render_home(self):
        if not hasattr(self, "home_actions"):
            return
        entries = self.desktop_snapshot
        current = workspace_identifier(self.workspace)
        managed = read(self.workspace / "config/sandbox.json", {})
        active = next((item for item in entries if item["id"] == current), None)
        managed = managed and (managed.get("host"), managed.get("port")) == (self.config["host"], self.config["vnc_port"])
        configured = bool(managed) or bool(self.checked_desktops.get(current)) or bool(active and active["state"] == "Running")
        signature = (current, configured, self.ready(), tuple((i["id"], i["state"], i["name"]) for i in entries))
        if signature == self.home_summary:
            return
        self.home_summary = signature
        self.home_workspace.set(f"Active workspace: {self.workspace.name}")
        for widget in self.home_actions.winfo_children():
            widget.destroy()
        if not configured:
            card = ttk.LabelFrame(self.home_actions, text="Start with a desktop", padding=14)
            card.pack(fill="x", pady=(4, 8))
            ttk.Label(card, text="Create an Ubuntu desktop using Docker or Podman.", wraplength=485).pack(anchor="w")
            actions = ttk.Frame(card)
            actions.pack(fill="x", pady=(8, 0))
            ttk.Button(actions, text="Create Sandbox", command=self.begin_sandbox).pack(side="left", padx=(0, 7))
            ttk.Button(actions, text="Connect Existing Desktop", command=self.edit_connection).pack(side="left")
        else:
            card = ttk.LabelFrame(self.home_actions, text="Active Desktop", padding=14)
            card.pack(fill="x", pady=(4, 8))
            status = active["state"] if active else "Checking"
            ttk.Label(card, text=f"{self.workspace.name}  ·  {'Reachable' if status == 'Running' and not managed else status}", font=("TkDefaultFont", 13, "bold")).pack(anchor="w")
            actions = ttk.Frame(card)
            actions.pack(fill="x", pady=(8, 0))
            if status == "Running":
                ttk.Button(actions, text="Open Desktop", command=lambda: self.open_recorder("web")).pack(side="left", padx=(0, 6))
                ttk.Button(actions, text="Record", command=self.open_recorder).pack(side="left", padx=(0, 6))
            else:
                command = self.begin_sandbox if managed else self.edit_connection
                ttk.Button(actions, text="Start Sandbox" if managed else "Edit Connection", command=command).pack(side="left", padx=(0, 6))
            ttk.Button(actions, text="2×2 Multi-View", command=self.open_multiview).pack(side="left", padx=(0, 6))
            ttk.Button(actions, text="All Sandboxes", command=lambda: self.navigate(4)).pack(side="left")
        other = [item for item in entries if item["id"] != current]
        if other:
            roster = ttk.LabelFrame(self.home_actions, text="Other Desktops", padding=(10, 6))
            roster.pack(fill="x", pady=(2, 8))
            for item in other[:2]:
                row = ttk.Frame(roster)
                row.pack(fill="x", pady=2)
                status = "Reachable" if item["state"] == "Running" and item.get("type") == "external" else item["state"]
                ttk.Label(row, text=f'{item["name"]}  ·  {status}').pack(side="left")
                ttk.Button(row, text="Select", command=lambda target=item["path"]: self.open_workspace_view(target)).pack(side="right")
        if not self.ready():
            ttk.Label(self.home_actions, text="Engine and OCR setup are available in Settings & Diagnostics.",
                      style="Muted.TLabel", wraplength=515).pack(anchor="w", pady=(4, 0))

    def open_workspace_view(self, path):
        self.select_workspace(path)
        self.navigate(4)

    def build_quick_start(self, page):
        self.heading(page, "Quick Start", "Set up a desktop, then make your first recording. No AI account is required.")
        first = ttk.LabelFrame(page, text="1. Choose a desktop", padding=(10, 5))
        first.pack(fill="x", pady=(0, 7))
        self.quick_path = tk.StringVar(value="new")
        modes = ttk.Frame(first)
        modes.pack(fill="x")
        for label, mode in (("Create an Ubuntu Sandbox", "new"), ("Connect an Existing Desktop", "existing")):
            ttk.Radiobutton(modes, text=label, value=mode, variable=self.quick_path,
                            command=self.refresh_quick_choice).pack(side="left", padx=(0, 8))
        self.quick_workspace = tk.StringVar()
        ttk.Label(first, textvariable=self.quick_workspace, style="Muted.TLabel").pack(side="left", pady=(4, 0))
        ttk.Button(first, text="Change Workspace…", command=self.choose_workspace).pack(side="right")

        self.quick_setup = ttk.LabelFrame(page, text="2. Get the desktop ready", padding=(10, 6))
        self.quick_setup.pack(fill="x", pady=(0, 7))
        self.quick_new = ttk.Frame(self.quick_setup)
        ttk.Label(self.quick_new, text="Choose a running container engine. The first setup may take a while.",
                  wraplength=510).pack(anchor="w")
        actions = ttk.Frame(self.quick_new)
        actions.pack(fill="x", pady=(4, 0))
        ttk.Combobox(actions, values=("Docker Desktop", "Podman Desktop"), textvariable=self.engine,
                     width=18, state="readonly").pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Set Up Sandbox", command=lambda: self.open_sandbox(open_when_ready=False)).pack(side="left")
        self.quick_existing = ttk.Frame(self.quick_setup)
        ttk.Label(self.quick_existing, text="Use the VNC address of a desktop you already manage.",
                  wraplength=510).pack(anchor="w")
        fields = ttk.Frame(self.quick_existing)
        fields.pack(fill="x", pady=4)
        fields.columnconfigure(0, weight=3)
        fields.columnconfigure(1, weight=1)
        fields.columnconfigure(2, weight=2)
        for i, (label, variable) in enumerate((("Host", self.host), ("Port", self.vnc_port), ("Password (optional)", self.vnc_password))):
            ttk.Label(fields, text=label).grid(row=0, column=i, sticky="w", padx=(0, 6))
            ttk.Entry(fields, textvariable=variable, width=12 if i == 1 else 20,
                      show="•" if i == 2 else "").grid(row=1, column=i, sticky="ew", padx=(0, 6))
        actions = ttk.Frame(self.quick_existing)
        actions.pack(fill="x")
        ttk.Button(actions, text="Save and Test", command=self.check_target).pack(side="left", padx=(0, 5))
        ttk.Button(actions, text="Prepare Recording Tools", command=lambda: self.prepare(allow_sandbox=False)).pack(side="left")

        final = ttk.LabelFrame(page, text="3. Make your first recording", padding=(10, 5))
        final.pack(fill="x", pady=(0, 6))
        self.quick_status = tk.StringVar()
        ttk.Label(final, textvariable=self.quick_status, wraplength=510).pack(anchor="w")
        controls = ttk.Frame(final)
        controls.pack(fill="x", pady=(4, 0))
        self.quick_record = ttk.Button(controls, text="Record a Workflow", command=self.open_recorder, state="disabled")
        self.quick_record.pack(side="left", padx=(0, 4))
        self.quick_open = ttk.Button(controls, text="Open Desktop", command=lambda: self.open_recorder("web"), state="disabled")
        self.quick_open.pack(side="left")
        ttk.Button(controls, text="Back to Home", command=lambda: self.navigate(6)).pack(side="right")
        self.refresh_quick_choice()

    def refresh_quick_choice(self):
        is_new = self.quick_path.get() == "new"
        self.quick_new.pack_forget()
        self.quick_existing.pack_forget()
        (self.quick_new if is_new else self.quick_existing).pack(fill="x")
        self.refresh_quick_status()

    def refresh_quick_status(self):
        self.quick_workspace.set(f"Workspace: {self.workspace.name}")
        target = self.config["host"], self.config["vnc_port"]
        matched_form = (self.host.get().strip(), self.vnc_port.get().strip()) == (target[0], str(target[1]))
        # An earlier connection result is about the saved target, not unsaved edits.
        reached = matched_form and (self.target_checked == target or any(
            item["id"] == workspace_identifier(self.workspace) and item["state"] == "Running"
            and (item["host"], item["port"]) == target for item in self.desktop_snapshot))
        if self.busy:
            detail = "Working… Watch the status at the bottom of the window."
        elif not reached:
            detail = "Set up the sandbox or test the existing desktop before recording."
        elif not self.ready():
            detail = ("Desktop found. Select Prepare Recording Tools to finish setup."
                      if self.quick_path.get() == "existing" else "Select Set Up Sandbox to prepare the recording tools.")
        else:
            detail = "Ready. Record a simple action, such as typing a line in a blank text editor."
        self.quick_status.set(detail)
        state = ["!disabled"] if not self.busy and reached and self.ready() else ["disabled"]
        self.quick_record.state(state)
        self.quick_open.state(state)

    def build_diagnostics(self, parent):
        self.diag_status = tk.StringVar(value="No checks run for this workspace.")
        ttk.Label(parent, textvariable=self.diag_status).pack(anchor="w", pady=(0, 8))
        self.diag_rows = ttk.Frame(parent)
        self.diag_rows.pack(fill="x", expand=True, anchor="n")
        actions = ttk.Frame(parent)
        actions.pack(fill="x", pady=(12, 0))
        self.diag_button = ttk.Button(actions, text="Run Checks", command=self.check_diagnostics)
        self.diag_button.pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Open Latest Log", command=self.open_log).pack(side="left")

    def check_diagnostics(self):
        if self.diag_running:
            return
        workspace, config = self.workspace, dict(self.config)
        engine = config.get("sandbox_engine", "Docker Desktop")
        connected = bool(self.gateway or self.http_server)
        target = (config["host"], config["vnc_port"])
        self.diag_running = True
        self.diag_button.state(["disabled"])
        self.diag_status.set("Checking saved settings…")
        def run():
            engine_result = engine_state(engine)
            try:
                vnc_banner(*target)
                screen = "Reachable", "The saved address returned a VNC banner; authentication was not tested."
            except (OSError, ValueError):
                screen = "Check connection", f"No VNC response at {target[0]}:{target[1]}."
            try:
                have_environment = environment_ready(workspace)
            except (OSError, ValueError):
                have_environment = False
            self.events.put(("diagnostics", (workspace, config, [
                ("Container Engine", *engine_result, "engine"),
                ("Desktop Connection", *screen, "vnc"),
                ("Python & OCR Setup", "Prepared" if have_environment else "Setup required",
                 "The workspace's setup marker is present." if have_environment else "Prepare the workspace environment first.", "setup"),
                ("Agent Connection", "Local service running" if connected else "Optional",
                 "Verify the tool list in your AI app." if connected else "No local MCP service is running in this app.", "agent"),
            ])))
        threading.Thread(target=run, daemon=True).start()

    def render_diagnostics(self, rows):
        from datetime import datetime
        self.diag_status.set(f"Last checked: {datetime.now():%Y-%m-%d %H:%M:%S} · {self.workspace.name}")
        for child in self.diag_rows.winfo_children():
            child.destroy()
        actions = {"engine": ("Engine Settings", lambda: self.navigate(4)),
                   "vnc": ("Edit Connection", self.edit_connection),
                   "setup": ("Environment Setup", self.general_settings),
                   "agent": ("Connection Settings", lambda: self.navigate(3))}
        for name, state, detail, page in rows:
            item = ttk.Frame(self.diag_rows, padding=(4, 5))
            item.pack(fill="x")
            label, action = actions[page]
            ttk.Button(item, text=label, command=action).pack(side="right", padx=(8, 0))
            ttk.Label(item, text=f"{name}  ·  {state}", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
            ttk.Label(item, text=detail, wraplength=365, style="Muted.TLabel").pack(anchor="w")

    def general_settings(self):
        self.navigate(0)
        self.settings_tabs.select(0)

    def build_history(self, parent):
        self.heading(parent, "Run History", "See who ran a workflow, where it ran, and what happened.")
        filters = ttk.Frame(parent)
        filters.pack(fill="x")
        self.run_filter = ttk.Combobox(filters, state="readonly", width=21, values=("All Runs", "Manual", "Agents", "Unknown"))
        self.run_filter.current(0)
        self.run_filter.pack(side="left", padx=(0, 5))
        self.run_filter.bind("<<ComboboxSelected>>", lambda _: self.render_history())
        ttk.Button(filters, text="Refresh", command=self.refresh_history).pack(side="left")
        self.run_rows = []
        self.run_list = []
        run_table = ttk.Frame(parent)
        run_table.pack(fill="both", expand=True, pady=8)
        self.run_tree = ttk.Treeview(run_table, show="headings", selectmode="browse",
                                    columns=("title", "actor", "target", "status", "time"), height=10)
        for key, label, width in (("title", "Workflow", 158), ("actor", "Executor", 112), ("target", "Sandbox", 105),
                                  ("status", "Result", 70), ("time", "Time (UTC)", 119)):
            self.run_tree.heading(key, text=label)
            self.run_tree.column(key, width=width, minwidth=40)
        self.run_tree.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(run_table, orient="vertical", command=self.run_tree.yview)
        scroll.pack(side="right", fill="y")
        self.run_tree.configure(yscrollcommand=scroll.set)
        self.run_detail = tk.StringVar(value="Select a run to see its stages.")
        ttk.Label(parent, textvariable=self.run_detail, wraplength=545, justify="left").pack(anchor="w")
        self.run_tree.bind("<<TreeviewSelect>>", self.show_run)
        self.run_tree.bind("<Double-1>", self.show_run_details)
        self.button(parent, "Open Run Details", self.show_run_details)

    def refresh_history(self):
        self.history_revision += 1
        revision = self.history_revision
        profile = read(PROFILE, {})
        entries = workspace_catalog({**profile, "workspaces": list(dict.fromkeys(
            [*(profile.get("workspaces") or []), str(self.workspace)]))})
        root = PROFILE.expanduser().resolve().parent / "agent-sandboxes" if os.name == "posix" else None
        def run():
            self.events.put(("history", (revision, history(entries, root))))
        threading.Thread(target=run, daemon=True).start()

    def render_history(self):
        selection = self.run_filter.get()
        choices = {}
        for item in self.run_rows:
            if item["actor_key"]:
                choices[f'{item["actor"]} · {item["target"]} ({item["actor_key"][:8]})'] = item["actor_key"]
        self.run_filter.configure(values=("All Runs", "Manual", "Agents", "Unknown", *sorted(choices)))
        if selection not in self.run_filter["values"]:
            self.run_filter.current(0)
            selection = "All Runs"
        kind = {"Manual": "manual", "Agents": "agent", "Unknown": "unknown"}.get(selection)
        self.run_list = [row for row in self.run_rows if (not kind or row["kind"] == kind)
                         and (selection not in choices or row["actor_key"] == choices[selection])]
        self.run_tree.delete(*self.run_tree.get_children())
        for i, row in enumerate(self.run_list):
            self.run_tree.insert("", "end", iid=str(i), values=(
                row["title"], row["actor"], row["target"], row["state"], row["time"].strftime("%m-%d %H:%M")))
        self.run_detail.set("Select a run to see its stages." if self.run_list else "No matching runs.")
        latest = self.run_rows[:2]
        self.home_recent.set("\n".join(f'{row["title"]} · {row["actor"]} · {row["state"]}' for row in latest)
                             if latest else "No recorded runs yet.")

    def show_run(self, _event=None):
        selected = self.run_tree.selection()
        if not selected:
            return
        row = self.run_list[int(selected[0])]
        stages = "   •   ".join(f"{name}: {state}" for name, state in row["stages"][:4])
        self.run_detail.set(stages or "No stage details recorded.")

    def show_run_details(self, _event=None):
        selected = self.run_tree.selection()
        if not selected:
            return
        row = self.run_list[int(selected[0])]
        popup = tk.Toplevel(self.root)
        popup.title("Run Details")
        popup.transient(self.root)
        body = ttk.Frame(popup, padding=16)
        body.pack(fill="both", expand=True)
        self.heading(body, row["title"], f'{row["actor"]} · {row["target"]} · {row["state"]}')
        tree = ttk.Treeview(body, columns=("stage", "result"), show="headings", height=12)
        tree.heading("stage", text="Stage")
        tree.heading("result", text="Result")
        tree.column("stage", width=330)
        tree.column("result", width=105)
        for name, state in row["stages"]:
            tree.insert("", "end", values=(name, state))
        if not row["stages"]:
            tree.insert("", "end", values=("No stage details recorded.", ""))
        scroll = ttk.Scrollbar(body, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        popup.bind("<Escape>", lambda _event: popup.destroy())

    def prepare_agent_sandbox_command(self, *args, vnc=None):
        interpreter = python(self.workspace) if self.ready() else sys.executable
        return partial(sandbox_operator, interpreter, SERVER / "isolated.py", isolated_root(),
                       isolated_engine(self.engine.get()), *args, vnc=vnc)

    def agent_sandbox_command(self, *args):
        return self.prepare_agent_sandbox_command(*args)()

    def update_agent_sandbox_page(self, event=None):
        current = self.notebook.select()
        self.nav_choice.set(next((i for i in (0, 2, 3, 4, 6, 7)
                                  if str(self.pages[i]) == current), 4 if current == str(self.pages[5]) else 6 if current == str(self.pages[8]) else 0))
        if current == str(self.pages[5]):
            self.agent_sandboxes.refresh()
        else:
            self.agent_sandboxes.hide()
        if current == str(self.pages[7]):
            self.refresh_history()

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
        self.navigate(4)
        self.status.set("Choose an engine and select Start Sandbox. Existing recordings are preserved.")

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
                vnc_banner(*target, timeout=4)
                self.events.put(("target_ok", target))
            except (OSError, ValueError):
                self.events.put(("target_error", "Cannot reach the VNC desktop. Check its host and port, or start it in Sandboxes."))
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
        self.python_location.set(f"Python environment: {python(self.workspace)}")
        self.refresh_desktops(schedule=False)
        self.render_home()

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
                    vnc_banner(entry["host"], entry["port"], timeout=0.4)
                    entry["state"] = "Running"
                except (OSError, ValueError):
                    if entry["state"] != "Stopped":
                        entry["state"] = "Offline"
            self.events.put(("desktops", entries))
        threading.Thread(target=probe, daemon=True).start()

    def show_desktops(self, entries):
        self.desktop_snapshot = entries
        labels = [f"#{item['number']} {item['name']} · {item['host']}:{item['port']} "
                  f"({'Reachable' if item['state'] == 'Running' and item.get('type') == 'external' else item['state']})"
                  for item in entries]
        self.desktop_picker.configure(values=labels)
        active = workspace_identifier(self.workspace)
        index = next((i for i, item in enumerate(entries) if item["id"] == active), -1)
        if index >= 0:
            self.desktop_picker.current(index)
        count = sum(item["state"] == "Running" for item in entries)
        self.desktop_status.configure(text=f"{count} desktop(s) reachable. Multi-View shows four desktops per page; select a tile to control it.")
        self.send_multiview_entries()
        self.render_home()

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
            self.general_settings()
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
        self.target_checked = None
        self.diag_status.set("No checks run for this workspace.")
        for row in self.diag_rows.winfo_children():
            row.destroy()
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
            self.checked_desktops.pop(workspace_identifier(self.workspace), None)
        Path(new["recordings"]).mkdir(parents=True, exist_ok=True)
        write(self.workspace / "config/desktop.json", new)
        profile = select(self.workspace)
        profile["mcp_port"] = ports[0]
        write(PROFILE, profile)
        if self.config != new:
            self.diag_status.set("Settings changed. Run checks for the saved settings.")
            for row in self.diag_rows.winfo_children():
                row.destroy()
        self.config = new
        self.status.set("Settings saved.")
        self.render_home()

    def prepare(self, *, allow_sandbox=True):
        self.editable()
        self._setup_can_start_sandbox = allow_sandbox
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

    def open_sandbox(self, stop=False, *, open_when_ready=True):
        if self.busy:
            return
        # Check before a potentially long image build, not after the target changes.
        self.editable()
        if not stop:
            self.save()
        engine = "docker" if self.engine.get() == "Docker Desktop" else "podman"
        mode = {"CPU": "cpu", "Mesa GPU": "mesa", "NVIDIA GPU": "nvidia"}[self.graphics.get()]
        device_id = None
        if not stop and mode != "cpu":
            from sandbox_runtime import gpu_inventory, saved_gpu_device
            candidates = gpu_inventory(engine, mode)
            device_id = saved_gpu_device(self.workspace, engine, mode)
            if not candidates:
                raise ValueError("No compatible GPU device was found for this mode.")
            if not any(item["id"] == device_id for item in candidates) and (device_id or len(candidates) > 1):
                options = "\n".join(f"{i}. {item['name']}" for i, item in enumerate(candidates, 1))
                picked = simpledialog.askinteger("Choose GPU device", options, parent=self.root,
                                                 minvalue=1, maxvalue=len(candidates))
                if picked is None:
                    return
                device_id = candidates[picked - 1]["id"]
        self._open_after_setup = open_when_ready
        self._sandbox_selection = (self.engine.get(), self.graphics.get())
        self.busy = True
        self.status.set("Stopping Ubuntu…" if stop else f"Preparing Ubuntu XFCE. Log: {self.workspace / 'sandbox' / (engine + '-' + mode + '.log')}")
        def run():
            try:
                if not stop:
                    state, detail = engine_state(self._sandbox_selection[0])
                    if state != "Ready":
                        raise ValueError(detail)
                if not stop and not self.ready():
                    install(self.workspace, self.config, lambda msg: self.events.put(("progress", msg)))
                result = compose(self.workspace, mode, stop, engine=engine, device_id=device_id)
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
                    env={**environment(self.workspace, self.config), "RPA_UI_MANUAL_HISTORY": "1"})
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
        if hasattr(self, "collection_controls"):
            self.collection_controls.refresh()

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
            if kind == "diagnostics":
                workspace, checked_config, rows = value
                self.diag_running = False
                self.diag_button.state(["!disabled"])
                if self.workspace == workspace and self.config == checked_config:
                    self.render_diagnostics(rows)
                continue
            if kind == "history":
                revision, rows = value
                if revision == self.history_revision:
                    self.run_rows = rows
                    self.render_history()
                continue
            if kind in ("target_ok", "target_error", "packages_done", "packages_error"):
                self.busy = False
                if kind == "target_ok":
                    self.target_checked = value
                    self.checked_desktops[workspace_identifier(self.workspace)] = value
                    self.render_home()
                    self.status.set("VNC desktop found. Open the desktop to connect and choose a workflow.")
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
                        self.save()
                        self.target_checked = (host, port)
                        self.checked_desktops[workspace_identifier(self.workspace)] = (host, port)
                        self.remember_password()
                        if getattr(self, "_open_after_setup", True):
                            self.open_recorder("web")
                        self.status.set("Ubuntu desktop is ready. Open it or record your first workflow.")
                        self.refresh_desktops(schedule=False)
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
                    if kind == "done" and getattr(self, "_setup_can_start_sandbox", True) and self.include_sandbox.get():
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
                self.refresh_history()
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
        self.next_step.set(guidance.replace("View Sandbox", "Sandboxes").replace("in Recordings", "under Settings & Diagnostics").replace("in Collections", "in Workflows"))
        if self.notebook.select() == str(self.pages[8]):
            self.refresh_quick_status()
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
