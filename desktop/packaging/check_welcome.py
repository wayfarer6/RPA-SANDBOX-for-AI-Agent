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
        root.update()
        assert app.notebook.select() == str(app.pages[6]), "Home must be the initial page."
        app.navigate(8)
        root.update()
        assert app.quick_new.winfo_ismapped()
        assert app.quick_record.instate(["disabled"])
        app.quick_path.set("existing")
        app.refresh_quick_choice()
        root.update()
        assert app.quick_existing.winfo_ismapped() and not app.quick_new.winfo_ismapped()
        app.target_checked = (app.config["host"], app.config["vnc_port"])
        from unittest.mock import patch
        with patch.object(app, "ready", return_value=True):
            app.refresh_quick_status()
            assert not app.quick_record.instate(["disabled"])
            saved_port = app.vnc_port.get()
            app.vnc_port.set("5901")
            app.refresh_quick_status()
            assert app.quick_record.instate(["disabled"])
            app.vnc_port.set(saved_port)
        app.target_checked = None
        app.quick_path.set("new")
        app.refresh_quick_choice()
        app.edit_connection()
        root.update()
        assert app.notebook.select() == str(app.pages[0])
        assert app.settings_tabs.select() == str(app.connection_settings)
        before_settings = app.config.copy()
        from unittest.mock import patch
        with patch("welcome.engine_state", return_value=("Ready", "Fixture ready")), \
             patch("welcome.vnc_banner", side_effect=OSError):
            app.settings_tabs.select(2)
            app.check_diagnostics()
            deadline = time.monotonic() + 5
            while app.diag_running and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
        assert "Last checked" in app.diag_status.get()
        assert app.config == before_settings
        assert not (workspace / "sandbox").exists()
        app.navigate(6)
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

        from unittest.mock import patch
        from PIL import Image
        from collection_store import get_collection_icon_image
        app.notebook.select(app.pages[2])
        assert app.collection.get().startswith("🧃")
        app.collection_icon.current(list(app.collection_icon["values"]).index("🌐  Browser"))
        app.collection_icon.event_generate("<<ComboboxSelected>>")
        root.update()
        assert app.current()["icon"] == "browser" and app.collection.get().startswith("🌐")
        fixture = workspace / "shortcut.jpg"
        Image.new("RGB", (90, 70), "teal").save(fixture)
        # Run the real Tk button callback/preview; only the external OS chooser
        # result is supplied by the test so it can run unattended on CI.
        with patch("welcome.filedialog.askopenfilename", return_value=str(fixture)) as picker:
            app.choose_icon_button.invoke()
            picker.assert_called_once()
        fixture.unlink()
        root.update()
        assert app.current()["has_custom_icon"]
        assert get_collection_icon_image(app.recordings.get(), "juice-shop").startswith(b"\x89PNG")
        assert app.collection_icon_preview.width() == app.collection_icon_preview.height() == 32
        assert app.collection_image.cget("image")
        app.refresh("juice-shop")
        assert app.collection_icon_preview is not None
        app.remove_icon_button.invoke()
        root.update()
        assert not app.current().get("has_custom_icon")
        assert app.collection.get().startswith("🌐") and app.remove_icon_button.instate(["disabled"])

        assert app.notebook.tab(app.pages[5], "text") == "Private Agent Sandboxes"
        if os.name == "posix":
            from uuid import UUID
            manager = app.agent_sandboxes
            app.notebook.select(app.pages[5])
            root.update()
            assert not manager.tree.get_children()
            manager.name.insert(0, "-Planner")
            manager.sandbox_name.insert(0, "QA local")
            manager.allocate_button.invoke()
            root.update()
            identifier = manager.selected()
            assert UUID(identifier).version == 4
            assert manager.tree.item(identifier, "values") == ("QA local", "-Planner", identifier)
            assert "Created:" in manager.detail.get() and " UTC" in manager.detail.get()
            assert "Last used: Never" in manager.detail.get()
            assert manager.token.get() == "" and manager.token_field.cget("show") == "•"
            assert not any("sandbox_token" in item for item in app.agent_sandbox_command("list")["sandboxes"])
            assert set(app.agent_sandbox_command("show", identifier)) == {
                "sandbox_id", "sandbox_name", "agent_name", "created_at", "last_used_at"}
            manager.reveal_button.invoke()
            root.update()
            token = manager.token.get()
            assert len(token) == 43 and manager.token_field.cget("show") == ""
            assert token not in manager.status.get()
            app.notebook.select(app.pages[2])
            root.update()
            assert manager.token.get() == "" and manager.token_field.cget("show") == "•"
            app.notebook.select(app.pages[5])
            root.update()
            assert manager.selected() == identifier

            # Verify the explicit clipboard action without touching the user's
            # clipboard during the real Tk packaging check.
            clipboard = {}
            with patch.object(root, "clipboard_append", lambda value: clipboard.update(value=value)), \
                 patch.object(root, "clipboard_get", lambda: clipboard.get("value")), \
                 patch.object(root, "clipboard_clear", clipboard.clear):
                manager.copy_button.invoke()
                assert clipboard.get("value") == token and manager.token.get() == ""
                clipboard["value"] = "not the copied token"
                manager.clear_clipboard()
                assert clipboard.get("value") == "not the copied token"
                manager.copy_button.invoke()
                manager.clear_clipboard()
                assert not clipboard
            with patch("agent_sandboxes.messagebox.askyesno", return_value=False):
                manager.dispose_button.invoke()
            assert manager.tree.exists(identifier)
            with patch("agent_sandboxes.messagebox.askyesno", return_value=True):
                manager.dispose_button.invoke()
            deadline = time.monotonic() + 8
            while manager.disposing and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            assert not manager.disposing and not manager.tree.exists(identifier)
            assert "disposed" in manager.status.get()
            print("Agent Sandbox owner tab tested: creation, UUID, reveal/copy and confirmed local disposal.")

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
