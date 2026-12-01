import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from activity import engine_state, history, vnc_banner


def write_run(directory, digit, *, actor=None, title="Same workflow"):
    target = directory / "rpa-runs"
    target.mkdir(parents=True, exist_ok=True, mode=0o700)
    run_id = digit * 32
    path = target / (run_id + ".json")
    path.write_text(json.dumps({
        "id": run_id, "title": title, "status": "passed",
        "timestamp": "2026-12-01T00:00:00Z", "actor": actor,
        "stages": [{"name": "First stage", "status": "passed", "token": "not visible"}],
        "token": "not visible",
    }))
    path.chmod(0o600)
    return path


class DesktopActivityTests(unittest.TestCase):
    def test_vnc_check_checks_protocol_not_just_open_port(self):
        connection = MagicMock()
        connection.recv.side_effect = [b"RFB ", b"003.008\n"]
        with patch("activity.socket.create_connection") as connect:
            connect.return_value.__enter__.return_value = connection
            vnc_banner("127.0.0.1", 5900)
            connection.recv.side_effect = [b"HTTP/1.1 200"]
            with self.assertRaisesRegex(ValueError, "valid VNC"):
                vnc_banner("127.0.0.1", 5900)

    def test_engine_check_reports_connectivity_without_starting_anything(self):
        with patch("activity.shutil.which", return_value="/usr/bin/podman"), patch("activity.subprocess.run") as invoke:
            invoke.return_value.returncode = 1
            self.assertEqual(engine_state("Podman Desktop")[0], "Not responding")
            self.assertEqual(invoke.call_args.args[0], ["/usr/bin/podman", "info"])
            invoke.return_value.returncode = 0
            self.assertEqual(engine_state("Podman Desktop")[0], "Ready")

    def test_manual_named_agent_and_legacy_are_separate(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            local = root / "work" / "recordings"
            write_run(local, "a", actor={"kind": "manual"})
            write_run(local, "b")
            write_run(local, "c", actor={"kind": "agent", "name": "Sage"})
            rows = history([{"path": root / "work", "recordings": local}] * 2)
            self.assertEqual({row["actor"] for row in rows}, {"Manual", "Agent: Sage", "Unknown"})
            self.assertEqual({row["target"] for row in rows}, {"work"})
            self.assertEqual(len(rows), 3)
            self.assertNotIn("not visible", str(rows))

    @unittest.skipUnless(os.name == "posix", "private registry is POSIX only")
    def test_private_registry_checks_permissions_and_uses_recorded_executor(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            sandbox = root / "sandboxes" / "c7bdb196-bf40-4747-9905-cc018096f969"
            sandbox.parent.mkdir(mode=0o700)
            sandbox.mkdir(mode=0o700)
            owner = sandbox / "identity.json"
            owner.write_text(json.dumps({"sandbox_id": sandbox.name, "sandbox_name": "Work Demo", "agent_name": "Owner"}))
            owner.chmod(0o600)
            recordings = sandbox / "recordings"
            recordings.mkdir(mode=0o700)
            private = write_run(recordings, "a", actor={"kind": "agent", "name": "Executor"})
            # This path also appears in the workspace list; it is not read through that less strict entry point.
            entries = [{"path": sandbox, "recordings": recordings}]
            rows = history(entries, root)
            self.assertEqual([(r["actor"], r["target"], r["actor_key"]) for r in rows],
                             [("Agent: Executor", "Work Demo", sandbox.name)])
            private.chmod(0o644)
            self.assertEqual(history(entries, root), [])
