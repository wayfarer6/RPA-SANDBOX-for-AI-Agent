"""Owner-only desktop controls for the local isolated sandbox registry."""
from datetime import datetime, timezone
import json
import os
from queue import Empty, SimpleQueue
import re
import subprocess
from threading import Thread
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
import unicodedata
from uuid import UUID

TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
CLIPBOARD_MS = 30_000
REVEAL_MS = 30_000


def date_label(value, absent):
    if value is None:
        return absent
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if when.tzinfo is None:
            return "Unavailable"
        return when.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    except (AttributeError, TypeError, ValueError, OverflowError):
        return "Unavailable"


def label_valid(label):
    return 1 <= len(label) <= 80 and not any(unicodedata.category(ch).startswith("C")
                                              or unicodedata.category(ch) in ("Zl", "Zp") for ch in label)


def operator(interpreter, script, root, engine, *args, vnc=None):
    """Only call the local operator command; never echo its response or stderr."""
    try:
        result = subprocess.run(
            [str(interpreter), str(script), "--root", str(root), "--engine", engine, *args],
            input=json.dumps(vnc).encode("utf-8") if vnc is not None else None,
            capture_output=True, timeout=180 if args[0] == "dispose" else 5, check=False,
        )
        if result.returncode:
            reason = result.stderr.decode("utf-8", errors="replace")
            if "Sandbox capacity reached." in reason:
                raise ValueError("Sandbox capacity reached. Dispose an unused sandbox first.")
            if "No recoverable token is stored" in reason:
                raise ValueError("No recoverable owner token. Keep using the original protected credential, if available.")
            raise ValueError("The local sandbox registry could not complete this operation.")
        data = json.loads(result.stdout)
        if not isinstance(data, dict):
            raise ValueError("The local sandbox registry returned an invalid result.")
    except (OSError, subprocess.TimeoutExpired, UnicodeError, json.JSONDecodeError):
        raise ValueError("The local sandbox registry is unavailable.") from None
    return data


class AgentSandboxes:
    def __init__(self, parent, prepare_command, available):
        self.parent = parent
        self.window = parent.winfo_toplevel()
        self.prepare_command = prepare_command
        self.available = available
        self.disposing = False
        self.disposal_result = SimpleQueue()
        self.metadata = {}
        self.reveal_timer = self.clipboard_timer = None
        self.clipboard_token = None
        if os.name != "posix":
            ttk.Label(parent, text="Owner controls for private agent sandboxes require macOS or Linux.",
                      wraplength=680).pack(anchor="w")
            return
        ttk.Label(parent, text="Each local sandbox keeps its UUID. Sandbox names and agent names are display labels.",
                  wraplength=680).pack(anchor="w", pady=(0, 7))
        allocate = ttk.Frame(parent)
        allocate.pack(fill="x")
        ttk.Label(allocate, text="Agent name").pack(side="left")
        self.name = ttk.Entry(allocate)
        self.name.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Label(allocate, text="Sandbox name (optional)").pack(side="left")
        self.sandbox_name = ttk.Entry(allocate, width=15)
        self.sandbox_name.pack(side="left", fill="x", expand=True, padx=8)
        self.allocate_button = ttk.Button(allocate, text="Create Sandbox", command=self.create)
        self.allocate_button.pack(side="left", padx=(0, 4))
        self.refresh_button = ttk.Button(allocate, text="Refresh", command=self.refresh)
        self.refresh_button.pack(side="left", padx=(0, 4))
        self.dispose_button = ttk.Button(allocate, text="Dispose…", command=self.dispose)
        self.dispose_button.pack(side="left")
        self.assign_button = ttk.Button(allocate, text="Assign VNC…", command=self.assign_vnc)
        self.assign_button.pack(side="left", padx=4)

        table = ttk.Frame(parent)
        table.pack(fill="both", expand=True, pady=(9, 8))
        self.tree = ttk.Treeview(table, columns=("sandbox", "agent", "uuid"), show="headings",
                                 selectmode="browse", height=6)
        self.tree.heading("sandbox", text="Sandbox name")
        self.tree.heading("agent", text="Agent name")
        self.tree.heading("uuid", text="Sandbox UUID")
        self.tree.column("sandbox", width=175, minwidth=120)
        self.tree.column("agent", width=155, minwidth=110)
        self.tree.column("uuid", width=340, minwidth=305, stretch=False)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.detail = tk.StringVar(master=parent)
        ttk.Label(parent, textvariable=self.detail, wraplength=670).pack(anchor="w", pady=(0, 7))

        secrets = ttk.Frame(parent)
        secrets.pack(fill="x")
        ttk.Label(secrets, text="Owner token").pack(side="left")
        self.token = tk.StringVar(master=parent)
        self.token_field = ttk.Entry(secrets, state="readonly", textvariable=self.token, show="•")
        self.token_field.pack(side="left", fill="x", expand=True, padx=8)
        self.reveal_button = ttk.Button(secrets, text="Reveal Token", command=self.reveal)
        self.reveal_button.pack(side="left", padx=(0, 4))
        self.copy_button = ttk.Button(secrets, text="Copy Token", command=self.copy)
        self.copy_button.pack(side="left")
        self.status = tk.StringVar(master=parent, value="Refresh to find agent sandboxes stored on this computer.")
        ttk.Label(parent, textvariable=self.status, wraplength=670).pack(anchor="w", pady=(6, 0))
        self.on_select()

    def command(self, *args):
        return self.prepare_command(*args)()

    def selected(self):
        row = self.tree.selection()
        return row[0] if row else None

    def assign_vnc(self):
        identifier = self.selected()
        if not identifier or not self.available() or self.disposing:
            return
        name = simpledialog.askstring("Assign VNC desktop", "Desktop name", parent=self.window)
        if name is None:
            return
        port = simpledialog.askinteger("Assign VNC desktop", "Local VNC port on 127.0.0.1", initialvalue=5900,
                                       minvalue=1, maxvalue=65535, parent=self.window)
        if port is None:
            return
        password = simpledialog.askstring("Assign VNC desktop", "VNC password (optional)", show="•", parent=self.window)
        if password is None:
            return
        try:
            result = self.prepare_command("create", "--sandbox-name=" + name.strip(), "--vnc-stdin",
                                          "--", self.metadata[identifier]["agent"],
                                          vnc={"port": port, "password": password})()
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.refresh(result["sandbox_id"])
        self.status.set("VNC assigned. Use this entry’s UUID and token in the agent’s protected settings.")

    def refresh(self, selected=None):
        if os.name != "posix" or not self.available() or self.disposing:
            return
        self.hide()
        row = selected or self.selected()
        items = self.command("list").get("sandboxes")
        if not isinstance(items, list):
            raise ValueError("The local sandbox registry returned an invalid list.")
        rows = {}
        for item in items:
            try:
                identifier, agent = item["sandbox_id"], item["agent_name"]
                sandbox = item["sandbox_name"]
                if (str(UUID(identifier, version=4)) != identifier or not isinstance(agent, str)
                        or not isinstance(sandbox, str)):
                    raise ValueError
            except (AttributeError, TypeError, KeyError, ValueError):
                raise ValueError("The local sandbox registry returned an invalid sandbox.") from None
            rows[identifier] = {
                "agent": agent, "sandbox": sandbox,
                "created": date_label(item.get("created_at"), "Unavailable"),
                "used": date_label(item.get("last_used_at"), "Never"),
            }
        self.metadata = rows
        self.tree.delete(*self.tree.get_children())
        for identifier, item in sorted(rows.items(), key=lambda row: (row[1]["sandbox"].casefold(), row[0])):
            self.tree.insert("", "end", iid=identifier, values=(item["sandbox"], item["agent"], identifier))
        if row and self.tree.exists(row):
            self.tree.selection_set(row)
            self.tree.see(row)
        self.on_select()
        self.status.set(f"{len(rows)} agent sandbox(es). Tokens are hidden." if rows else
                        "No agent sandboxes. Enter an agent name and select Create Sandbox.")

    def create(self):
        if not self.available() or self.disposing:
            return
        name = self.name.get().strip()
        sandbox = self.sandbox_name.get().strip()
        if not label_valid(name):
            raise ValueError("Enter an agent name of 1–80 visible characters.")
        if sandbox and not label_valid(sandbox):
            raise ValueError("Enter a sandbox name of 1–80 visible characters, or leave it blank.")
        result = self.command("create", *(("--sandbox-name=" + sandbox,) if sandbox else ()), "--", name)
        self.name.delete(0, "end")
        self.sandbox_name.delete(0, "end")
        self.refresh(result.get("sandbox_id"))
        self.status.set("Sandbox created. Its desktop is not started yet; select Reveal Token or Copy Token if needed.")

    def dispose(self):
        identifier = self.selected()
        if not identifier or self.disposing or not self.available():
            return
        name = self.tree.item(identifier, "values")[0]
        if not messagebox.askyesno("Dispose of agent sandbox?",
                f"Permanently delete {name} ({identifier}), its files and recordings? "
                "Its owner token will stop working. This cannot be undone.",
                default=messagebox.NO, parent=self.window, icon=messagebox.WARNING):
            return
        command = self.prepare_command("dispose", identifier, "--confirm")
        self.disposing = True
        self.on_select()
        self.status.set("Disposing of the selected sandbox…")
        def run():
            try:
                result = command()
                self.disposal_result.put(result.get("status") == "disposed")
            except (OSError, ValueError, RuntimeError):
                self.disposal_result.put(False)
        Thread(target=run, daemon=True).start()
        self.window.after(100, self.check_disposal)

    def check_disposal(self):
        try:
            finished = self.disposal_result.get_nowait()
        except Empty:
            self.window.after(100, self.check_disposal)
            return
        self.disposing = False
        self.on_select()
        self.refresh()
        self.status.set("Sandbox disposed and token revoked." if finished else
                        "The sandbox could not be disposed. Check the registry before trying again.")

    def fetch_token(self):
        identifier = self.selected()
        if not self.available() or self.disposing or not identifier:
            return None
        result = self.command("show", identifier, "--include-token")
        token = result.get("sandbox_token")
        if result.get("sandbox_id") != identifier or not isinstance(token, str) or not TOKEN.fullmatch(token):
            raise ValueError("No recoverable owner token. Keep using the original protected credential, if available.")
        return token

    def hide(self):
        if os.name != "posix":
            return
        if self.reveal_timer is not None:
            self.window.after_cancel(self.reveal_timer)
            self.reveal_timer = None
        self.token.set("")
        self.token_field.configure(show="•")
        self.reveal_button.configure(text="Reveal Token")

    def on_select(self, event=None):
        self.hide()
        available = self.available() and not self.disposing
        selected = self.selected()
        detail = self.metadata.get(selected)
        self.detail.set(f"Created: {detail['created']}     Last used: {detail['used']}" if detail else
                        "Select a sandbox to see when it was created and last used.")
        state = "normal" if selected and available else "disabled"
        self.reveal_button.configure(state=state)
        self.copy_button.configure(state=state)
        self.dispose_button.configure(state=state)
        self.assign_button.configure(state=state)
        for control in (self.name, self.sandbox_name, self.refresh_button, self.allocate_button):
            control.configure(state="normal" if available else "disabled")

    def reveal(self):
        if self.token.get():
            self.hide()
            return
        token = self.fetch_token()
        if token:
            self.token_field.configure(show="")
            self.token.set(token)
            self.reveal_button.configure(text="Hide Token")
            self.reveal_timer = self.window.after(REVEAL_MS, self.hide)

    def clear_clipboard(self):
        if self.clipboard_timer is not None:
            self.window.after_cancel(self.clipboard_timer)
            self.clipboard_timer = None
        if self.clipboard_token is not None:
            try:
                if self.window.clipboard_get() == self.clipboard_token:
                    self.window.clipboard_clear()
            except tk.TclError:
                pass
            finally:
                self.clipboard_token = None

    def copy(self):
        token = self.fetch_token()
        if token:
            self.clear_clipboard()
            self.window.clipboard_clear()
            self.window.clipboard_append(token)
            self.clipboard_token = token
            self.clipboard_timer = self.window.after(CLIPBOARD_MS, self.clear_clipboard)
            self.status.set("Token copied. Paste into protected storage; the clipboard clears after 30 seconds if unchanged.")

    def close(self):
        self.hide()
        self.clear_clipboard()
