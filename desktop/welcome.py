"""The desktop Welcome window and Codex stdio entry point."""
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import webbrowser

from runtime import HERE, PROFILE, SERVER, environment, launcher_command, python, read, select, settings, write, prepare_windows_venv, workspace_catalog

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
from archives import export_collection, import_collection
from collection_store import WORKFLOW_ID, create_collection, list_collections, set_member


def install(workspace, config, report):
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
    def __init__(self, root):
        self.root = root
        root.tk.call("::msgcat::mclocale", "en")
        root.title("RPA Sandbox · Welcome")
        root.geometry("840x580")
        root.minsize(730, 490)
        root.report_callback_exception = lambda typ, exc, tb: messagebox.showerror("RPA Sandbox", str(exc), parent=root)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.gateway = None
        self.recorder = None
        self.busy = False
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
        shell = ttk.Frame(root, padding=20)
        shell.pack(fill="both", expand=True)
        icon = tk.PhotoImage(master=root, file=str(HERE / "icon.png"))
        root.iconphoto(True, icon)
        self.header_icon = icon.subsample(4)
        ttk.Label(shell, text="  RPA Sandbox", image=self.header_icon, compound="left", font=("TkDefaultFont", 24, "bold")).pack(anchor="w", pady=(0, 12))
        notebook = ttk.Notebook(shell)
        notebook.pack(fill="both", expand=True)
        self.pages = []
        for title in ("1  Environment", "2  Recordings", "3  Collections", "4  MCP Server", "5  Sandbox Setup"):
            page = ttk.Frame(notebook, padding=18)
            notebook.add(page, text=title)
            self.pages.append(page)
        a, b, c, d, e = self.pages
        ttk.Label(a, text="Registered workspaces · one MCP server · shared OCR").pack(anchor="w")
        self.workspace_picker = ttk.Combobox(a, state="readonly", width=80)
        self.workspace_picker.pack(fill="x", pady=(2, 5))
        self.workspace_picker.bind("<<ComboboxSelected>>", lambda event: self.select_workspace(self.workspace_picker.get()))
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
        self.button(a, "Set Up Environment", self.prepare)
        self.field(b, "Recordings and collections folder", self.recordings, self.choose_recordings)
        self.field(b, "VNC host", self.host)
        self.field(b, "VNC port", self.vnc_port)
        self.field(b, "VNC password (optional, this session only)", self.vnc_password, masked=True)
        actions = ttk.Frame(b)
        actions.pack(anchor="w", pady=(6, 0))
        for label, action in (("Save Settings", self.save), ("Open Recorder GUI", self.open_recorder),
                              ("Open Web UI", lambda: self.open_recorder("web"))):
            ttk.Button(actions, text=label, command=action).pack(side="left", padx=(0, 6))
        self.collection = ttk.Combobox(c, state="readonly", width=60)
        self.collection.pack(fill="x")
        self.collection.bind("<<ComboboxSelected>>", lambda event: self.show_members())
        self.members = tk.Listbox(c, height=6, exportselection=False)
        self.members.pack(fill="both", expand=True, pady=7)
        actions = ttk.Frame(c)
        actions.pack(fill="x")
        for title, action in (("New Collection", self.new_collection), ("Add Recording", self.add_member),
                              ("Export ZIP", self.export), ("Import ZIP", self.load_zip), ("Refresh", self.refresh)):
            ttk.Button(actions, text=title, command=action).pack(side="left", padx=(0, 4))
        self.field(d, "Shared local MCP port", self.port)
        self.workspace_summary = ttk.Label(d, wraplength=680)
        self.workspace_summary.pack(anchor="w", pady=5)
        ttk.Label(d, textvariable=self.mcp_status).pack(anchor="w", pady=5)
        self.button(d, "Start Server", self.start)
        self.button(d, "Stop Server", self.stop)
        ttk.Label(d, text="One server serves every registered workspace. Agents select workspace_id. Reconnect clients after adding workspaces.",
                  wraplength=680).pack(anchor="w", pady=(12, 2))
        self.button(d, "Copy Codex Configuration", self.copy_config)
        self.button(d, "Copy MCP Client JSON", lambda: self.copy_config(False))
        self.engine = tk.StringVar(value=self.config.get("sandbox_engine", "Docker Desktop"))
        self.graphics = tk.StringVar(value=self.config.get("sandbox_graphics", "CPU"))
        ttk.Label(e, text="Ubuntu 24.04 · XFCE desktop · Firefox · 1920 × 1080").pack(anchor="w", pady=(0, 10))
        ttk.Label(e, text="Install and start Docker Desktop or Podman Desktop before setting up the sandbox.",
                  wraplength=660).pack(anchor="w", pady=(0, 4))
        ttk.Label(e, text="Windows GPU workloads require the WSL 2 backend, Linux containers, and a compatible GPU driver.",
                  wraplength=660).pack(anchor="w", pady=(0, 10))
        for label, var, choices in (("Container engine", self.engine, ("Docker Desktop", "Podman Desktop")),
                                    ("Graphics", self.graphics, ("CPU", "Mesa GPU", "NVIDIA GPU"))):
            ttk.Label(e, text=label).pack(anchor="w")
            ttk.Combobox(e, state="readonly", textvariable=var, values=choices).pack(anchor="w", pady=(0, 7))
        ttk.Label(e, text="Ubuntu home files are saved under sandbox/volumes in your workspace.").pack(anchor="w", pady=6)
        self.button(e, "Set Up & Open Ubuntu Desktop", self.open_sandbox)
        self.button(e, "Stop Ubuntu Desktop", lambda: self.open_sandbox(stop=True))
        ttk.Label(shell, textvariable=self.status, wraplength=760).pack(anchor="w", pady=(10, 0))
        self.populate()
        self.root.after(150, self.poll)

    def field(self, parent, label, variable, chooser=None, *, masked=False):
        ttk.Label(parent, text=label).pack(anchor="w")
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(2, 7))
        ttk.Entry(row, textvariable=variable, show="*" if masked else "", state="readonly" if chooser else "normal").pack(side="left", fill="x", expand=True)
        if chooser:
            ttk.Button(row, text="Browse…", command=chooser).pack(side="left", padx=(5, 0))

    def button(self, parent, title, action):
        ttk.Button(parent, text=title, command=action).pack(anchor="w", pady=3)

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
        self.env_status.configure(text="Ready" if self.ready() else "Setup required")

    def ready(self):
        return python(self.workspace).is_file() and (self.workspace / ".venv/.rpa-ready.json").is_file()

    def require_ready(self):
        if not self.ready() or self.busy:
            raise ValueError("Complete setup in the Environment tab first.")

    def editable(self):
        if self.busy or (self.recorder and self.recorder.poll() is None):
            raise ValueError("Finish setup and close the current recorder before changing workspace settings.")

    def choose_workspace(self):
        self.editable()
        path = filedialog.askdirectory(title="Choose a workspace folder", initialdir=self.workspace.parent)
        if path:
            self.select_workspace(path)

    def select_workspace(self, path):
        self.editable()
        self.workspace = Path(path).resolve()
        select(self.workspace)
        self.config = settings(self.workspace)
        self.populate()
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
        ports = (int(self.port.get()), int(self.vnc_port.get()))
        if not host or any(p < 1 or p > 65535 for p in ports):
            raise ValueError("Enter a VNC host and port numbers from 1 to 65535.")
        profile = read(PROFILE, {})
        if self.gateway and ports[0] != profile.get("mcp_port", self.config["port"]):
            raise ValueError("Stop the server before changing the shared MCP port.")
        new = dict(recordings=self.recordings.get(), port=ports[0], host=host, vnc_port=ports[1],
                   sandbox_engine=self.engine.get(), sandbox_graphics=self.graphics.get())
        if self.config != new:
            self.editable()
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
        if not stop:
            self.save()
        engine = "docker" if self.engine.get() == "Docker Desktop" else "podman"
        mode = {"CPU": "cpu", "Mesa GPU": "mesa", "NVIDIA GPU": "nvidia"}[self.graphics.get()]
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
        self.require_ready()
        self.save()
        if self.recorder is None or self.recorder.poll() is not None:
            # The Windows launcher uses pythonw, whose inherited console handles
            # cannot reliably carry recorder diagnostics. Keep a real log handle.
            with (self.workspace / "config/recorder.log").open("a", encoding="utf-8") as stream:
                self.recorder = subprocess.Popen([
                    python(self.workspace), SERVER / "gui_recorder-v7.py", "--gui", "--desktop-controls",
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
        labels = [f"{c['title']}  ({len(c['workflows'])})" for c in self.collections]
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
        if self.collection.current() >= 0:
            for item in self.current()["recordings"]:
                self.members.insert("end", f"{item['title']}  ·  {item['workflow']}")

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
            self.save()
            title = import_collection(self.recordings.get(), source)
            self.refresh()
            self.status.set(f"Imported collection · {title}")

    def start(self):
        if self.gateway:
            return
        self.require_ready()
        self.save()
        log = self.workspace / "config/mcp.log"
        env = environment(self.workspace, self.config)
        if self.vnc_password.get():
            env["RPA_SESSION_VNC_PASSWORD"] = self.vnc_password.get()
        with log.open("w", encoding="utf-8") as stream:
            self.gateway = subprocess.Popen([python(self.workspace), HERE / "gateway.py"],
                env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stream)
        process = self.gateway
        self.mcp_status.set("Starting…")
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
        self.mcp_status.set("Off")

    def copy_config(self, codex=True):
        command, *args = [*launcher_command(), "--mcp"]
        if codex:
            text = "[mcp_servers.rpa_sandbox]\ncommand = " + json.dumps(command, ensure_ascii=False) + "\nargs = " + json.dumps(args, ensure_ascii=False)
            text += "\n[mcp_servers.rpa_sandbox.env]\nRPA_DESKTOP_PROFILE = " + json.dumps(str(PROFILE))
        else:
            text = json.dumps({"mcpServers": {"rpa-sandbox": {"command": command, "args": args, "env": {"RPA_DESKTOP_PROFILE": str(PROFILE)}}}}, indent=2, ensure_ascii=False)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status.set("Shared MCP configuration copied. Agents can list, attach, or explicitly target registered workspaces.")

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind in ("sandbox", "sandbox_error"):
                self.busy = False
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
                    except (OSError, ValueError) as exc:
                        self.status.set(f"Ubuntu is ready on {host}:{port}. {exc}")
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
        if self.recorder and self.recorder.poll() is not None:
            code = self.recorder.returncode
            self.recorder.stdin.close()
            self.recorder = None
            self.status.set(f"Recorder exited with code {code}. See {self.workspace / 'config/recorder.log'}")
            self.refresh()
        self.root.after(150, self.poll)

    def close(self):
        if self.busy:
            self.status.set("Wait for setup to finish before closing the window.")
            return
        self.stop()
        if self.recorder:
            self.recorder.stdin.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Welcome(root)
    root.mainloop()
