"""Exercise the beginner setup path and connection guards in a staged app."""
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import tkinter as tk

resources = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(resources))
with tempfile.TemporaryDirectory() as temp:
    workspace = Path(temp)
    os.environ["RPA_DESKTOP_PROFILE"] = str(workspace / "profile.json")
    from runtime import select
    select(workspace)
    from welcome import Welcome
    root = tk.Tk()
    app = Welcome(root)
    errors = []
    root.report_callback_exception = lambda typ, exc, tb: errors.append(str(exc))
    try:
        app.poll()
        root.update()
        root.geometry("860x680")
        for page in app.pages:
            app.notebook.select(page)
            root.update()
            assert page.winfo_ismapped()
            def check_bounds(parent):
                for widget in parent.winfo_children():
                    if widget.winfo_ismapped():
                        assert widget.winfo_rootx() + widget.winfo_width() <= page.winfo_rootx() + page.winfo_width() + 2, widget
                        assert widget.winfo_rooty() + widget.winfo_height() <= page.winfo_rooty() + page.winfo_height() + 2, widget
                        check_bounds(widget)
            check_bounds(page)
        assert "Start with Ubuntu Sandbox" in app.next_step.get()
        app.load_sample()
        assert app.current()["id"] == "juice-shop" and app.members.size() == 8
        assert not app.collection_requirements()

        app.vnc_port.set("not a port")
        try:
            app.save()
            raise AssertionError("Invalid port accepted")
        except ValueError as exc:
            assert "whole numbers" in str(exc)
        app.vnc_port.set("5900")

        # A recorder using this target must be rejected before an image build starts.
        from types import SimpleNamespace
        from runtime import workspace_identifier
        key = workspace_identifier(app.workspace)
        app.recorders[key] = SimpleNamespace(poll=lambda: None)
        try:
            app.open_sandbox()
            raise AssertionError("Sandbox target change accepted while the recorder is active")
        except ValueError as exc:
            assert "recorder" in str(exc)
        finally:
            del app.recorders[key]
        app.gateway = object()
        try:
            app.install_collection_packages()
            raise AssertionError("Package installation accepted while MCP is active")
        except ValueError as exc:
            assert "stop the server" in str(exc).lower()
        finally:
            app.gateway = None
        assert not (workspace / "sandbox").exists()

        requirements = Path(app.recordings.get()) / ".collection-requirements/juice-shop.txt"
        requirements.parent.mkdir()
        requirements.write_text("# no extra packages in this fixture\n")
        app.show_members()
        assert not app.dependency_button.instate(["disabled"])
        app._sandbox_selection = ("Podman Desktop", "CPU")
        app.busy = True
        assert app.dependency_button.instate(["disabled"])
        from tkinter import ttk
        assert all(widget.instate(["disabled"]) for widget in app.pages[4].winfo_children()
                   if isinstance(widget, ttk.Combobox))
        app.engine.set("Docker Desktop")  # operation settings also survive programmatic edits
        app.events.put(("sandbox_error", "Fixture finished"))
        app.poll()
        assert app.engine.get() == "Podman Desktop"
        assert not app.dependency_button.instate(["disabled"])

        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            def greet():
                with listener.accept()[0] as connection:
                    connection.sendall(b"R")
                    time.sleep(.05)
                    connection.sendall(b"FB 003.008\n")
            thread = threading.Thread(target=greet, daemon=True)
            thread.start()
            app.vnc_port.set(str(port))
            app.check_target()
            deadline = time.monotonic() + 8
            while app.busy and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            assert not app.busy
            assert app.target_checked == ("127.0.0.1", port)
            assert "VNC desktop found" in app.status.get()
            thread.join(timeout=1)
        assert not errors, errors
        print("Welcome quick-start, bundled import, connection check and early target guard passed.")
    finally:
        app.close()
