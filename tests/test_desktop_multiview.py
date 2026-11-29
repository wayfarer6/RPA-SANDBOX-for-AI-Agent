"""Desktop workspace ownership and multi-view catalog regression checks."""
import importlib.util
import json
import queue
from types import ModuleType
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desktop"))
sys.path.insert(0, str(ROOT / "integrations/rpa-mcp"))
import runtime
if importlib.util.find_spec("tkinter") is None:
    tk_stub = ModuleType("tkinter")
    for name in ("filedialog", "messagebox", "simpledialog", "ttk"):
        setattr(tk_stub, name, Mock())
    sys.modules["tkinter"] = tk_stub
import welcome


class Variable:
    def __init__(self, value=""):
        self.value = value
    def get(self):
        return self.value
    def set(self, value):
        self.value = value


class DesktopMultiView(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.first, self.second = self.root / "first", self.root / "second"
        for index, folder in enumerate((self.first, self.second)):
            runtime.write(folder / "config/desktop.json", {"host": "127.0.0.1", "vnc_port": 5901 + index})
        self.profile = {"workspace": str(self.first), "workspaces": [str(self.first), str(self.second)]}

    def shell(self):
        app = welcome.Welcome.__new__(welcome.Welcome)
        app.workspace = self.first
        app.config = runtime.settings(self.first)
        app.recorders = {}
        app.session_passwords = {}
        app.busy = False
        app.host = Variable("127.0.0.1")
        app.vnc_port = Variable("5901")
        app.vnc_password = Variable("first-password")
        app.status = Variable()
        app.save = Mock()
        app.require_ready = Mock()
        return app

    def test_catalog_has_stable_workspace_ids_and_separate_targets_without_secrets(self):
        from broker import workspace_id
        entries = runtime.desktop_entries(self.profile)
        self.assertEqual([e["port"] for e in entries], [5901, 5902])
        self.assertEqual([e["number"] for e in entries], [1, 2])
        self.assertEqual(entries[0]["id"], workspace_id(self.first))
        self.assertNotEqual(entries[0]["id"], entries[1]["id"])
        self.assertTrue(all("password" not in item for item in entries))

    def test_switching_workspace_retains_active_recorder_and_password_ownership(self):
        app = self.shell()
        active = Mock()
        active.poll.return_value = None
        app.recorders[runtime.workspace_identifier(self.first)] = active
        def populate():
            app.host.set(app.config["host"])
            app.vnc_port.set(str(app.config["vnc_port"]))
            app.vnc_password.set("")
            app.remember_password()  # The picker refresh runs during real populate.
        app.populate = populate
        with patch.object(welcome, "select"):
            app.select_workspace(self.second)
            self.assertEqual(app.vnc_password.get(), "")
            self.assertIsNone(app.recorder)
            app.vnc_password.set("second-password")
            app.select_workspace(self.first)
        self.assertIs(app.recorder, active)
        self.assertEqual(app.vnc_password.get(), "first-password")
        active.terminate.assert_not_called()
        active.stdin.close.assert_not_called()

    def test_each_workspace_owns_its_recorder_and_open_reuses_only_that_process(self):
        app = self.shell()
        first_process, second_process = Mock(), Mock()
        for process in (first_process, second_process):
            process.poll.return_value = None
        with patch.object(welcome.subprocess, "Popen", side_effect=[first_process, second_process]) as spawn:
            app.open_recorder("web")
            app.workspace = self.second
            app.config = runtime.settings(self.second)
            app.host.set("127.0.0.1")
            app.vnc_port.set("5902")
            app.vnc_password.set("second-password")
            app.open_recorder("web")
            app.workspace = self.first
            app.config = runtime.settings(self.first)
            app.host.set("127.0.0.1")
            app.vnc_port.set("5901")
            app.vnc_password.set("first-password")
            app.open_recorder("gui")
        self.assertEqual(spawn.call_count, 2)
        self.assertEqual(len(app.recorders), 2)
        self.assertEqual(first_process.stdin.write.call_count, 2)
        self.assertEqual(second_process.stdin.write.call_count, 1)
        self.assertIn("first-password", first_process.stdin.write.call_args.args[0])
        self.assertNotIn("first-password", second_process.stdin.write.call_args.args[0])
        for call in spawn.call_args_list:
            self.assertNotIn("password", str(call.args[0]))
            self.assertEqual(call.kwargs["env"]["PYTHONIOENCODING"], "utf-8")

    def test_multiview_uses_workspace_python_and_updates_catalog_over_stdin(self):
        app = self.shell()
        app.desktop_snapshot = runtime.desktop_entries(self.profile)
        app.multiview = None
        app.events = queue.Queue()
        interpreter = runtime.python(self.first)
        interpreter.parent.mkdir(parents=True)
        interpreter.touch()
        (self.first / ".venv/.rpa-ready.json").write_text("{}")
        process = Mock()
        process.poll.return_value = None
        process.stdout.readline.return_value = json.dumps({"url": "http://127.0.0.1:1234/#private"})
        with patch.object(welcome.subprocess, "Popen", return_value=process) as spawn, \
                patch.object(welcome.threading, "Thread") as thread:
            app.open_multiview()
            thread.call_args.kwargs["target"]()
            app.desktop_snapshot.append({"id": "third", "path": str(self.root / "third"), "host": "127.0.0.1", "port": 5903})
            app.send_multiview_entries()
        self.assertEqual(spawn.call_args.args[0][0], interpreter)
        self.assertIn("--catalog-stdin", spawn.call_args.args[0])
        self.assertNotIn("first-password", str(spawn.call_args.args[0]))
        first = json.loads(process.stdin.write.call_args_list[0].args[0])
        latest = json.loads(process.stdin.write.call_args_list[-1].args[0])
        self.assertEqual(first[0]["password"], "first-password")
        self.assertEqual(len(latest), 3)
        self.assertEqual(app.events.get()[0], "multiview_ready")

    def test_shared_ready_environment_keeps_workspace_data_and_avoids_install(self):
        interpreter = runtime.python(self.first)
        interpreter.parent.mkdir(parents=True)
        interpreter.touch()
        (self.first / ".venv/.rpa-ready.json").write_text("{}")
        config = runtime.settings(self.second)
        config["environment_workspace"] = str(self.first)
        runtime.write(self.second / "config/desktop.json", config)
        self.assertEqual(runtime.python(self.second), interpreter)
        self.assertTrue(runtime.environment_ready(self.second))
        env = runtime.environment(self.second, config)
        self.assertEqual(env["VIRTUAL_ENV"], str(self.first / ".venv"))
        self.assertEqual(env["RPA_WORKSPACE"], str(self.second))
        self.assertEqual(env["RPA_RECORDINGS_DIR"], str(self.second / "recordings"))
        self.assertEqual(env["RPA_VNC_PORT"], "5902")
        with patch.object(welcome.subprocess, "run") as run:
            welcome.install(self.second, config, Mock())
        run.assert_not_called()
        self.assertFalse((self.second / ".venv").exists())

    def test_environment_reuse_rejects_cycles_and_unready_owner(self):
        runtime.write(self.second / "config/desktop.json", {"environment_workspace": str(self.first)})
        self.assertFalse(runtime.environment_ready(self.second))
        with self.assertRaisesRegex(ValueError, "not ready"):
            welcome.install(self.second, runtime.settings(self.second), Mock())
        runtime.write(self.first / "config/desktop.json", {"environment_workspace": str(self.second)})
        with self.assertRaisesRegex(ValueError, "cycle"):
            runtime.environment_workspace(self.second)

    def test_save_preserves_explicit_environment_owner(self):
        app = self.shell()
        app.config["environment_workspace"] = str(self.second)
        app.port = Variable("8765")
        app.recordings = Variable(str(self.first / "recordings"))
        app.engine = Variable("Podman Desktop")
        app.graphics = Variable("CPU")
        app.gateway = None
        profile = self.root / "profile.json"
        with patch.object(welcome, "PROFILE", profile), patch.object(runtime, "PROFILE", profile):
            welcome.Welcome.save(app)
        config = runtime.read(self.first / "config/desktop.json", {})
        self.assertEqual(config["environment_workspace"], str(self.second))
        self.assertEqual(config["recordings"], str(self.first / "recordings"))


if __name__ == "__main__":
    unittest.main()
