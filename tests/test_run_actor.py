import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCES = Path(__file__).resolve().parents[1] / "integrations" / "rpa-mcp"
sys.path.insert(0, str(SOURCES))
sys.path.insert(0, str(SOURCES.parents[1] / "sample-rpa"))
from pipelines import attach_run, browse
from record import WorkspaceToolbar
from server import run_actor


class RunActorTests(unittest.TestCase):
    def test_agent_provenance_comes_from_context_not_the_sandbox_column(self):
        with patch.dict(os.environ, {"RPA_ISOLATED_RUN_ACTOR": "Sage"}, clear=True):
            self.assertEqual(run_actor(), {"kind": "agent"})
            os.environ["RPA_ISOLATED_WORKER"] = "1"
            self.assertEqual(run_actor(), {"kind": "agent", "name": "Sage"})

    def test_manual_toolbar_and_mcp_write_distinct_actor_records(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            script = root / "2026-12-01-16-00-00.py"
            script.write_text("# replay fixture", encoding="utf-8")
            config = {"host": "127.0.0.1", "port": 5900}
            toolbar = WorkspaceToolbar(root, config, None)
            toolbar.control_url = "http://127.0.0.1:1"
            with patch.object(toolbar, "_set_selected_script", side_effect=lambda _path:
                              setattr(toolbar, "selected_script_info", {"title": "Browser demo"})), \
                    patch("record.subprocess.Popen") as popen, patch("record.threading.Thread") as thread:
                popen.return_value.wait.return_value = 0
                # Execute the real completion callback synchronously.
                thread.side_effect = lambda target, **_: type("Thread", (), {"start": staticmethod(target)})()
                toolbar.replay_selected(str(script), {"DEMO_PASSWORD": "test-secret"})
            self.assertFalse(toolbar.is_replaying)
            attach_run(root, "Browser demo", {"exit_code": 1, "workflow": script.stem},
                       actor={"kind": "agent", "name": "Sage"})
            attach_run(root, "Legacy", {"exit_code": 0, "workflow": script.stem})
            rows = {row["actor"]["kind"] if "actor" in row else "unknown": row for row in browse(root, "runs")}
            self.assertEqual(rows["manual"]["title"], rows["agent"]["title"])
            self.assertEqual(rows["agent"]["actor"], {"kind": "agent", "name": "Sage"})
            self.assertEqual(rows["manual"]["status"], "passed")
            self.assertEqual(rows["agent"]["status"], "failed")
            self.assertNotIn("test-secret", str(rows))
            self.assertNotIn("actor", rows["unknown"])
