"""Recorder drafts and operator control coverage on an isolated local fixture."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "integrations/rpa-mcp"
sys.path[:0] = [str(CORE), str(ROOT / "sample-rpa")]
from human_control import HumanControl, epoch, input_guard, set_owner, status
from multiview import MultiViewServer
from recorder_studio import Capture, Studio, read_events
import isolated


class DraftTests(unittest.TestCase):
    def test_unclean_restart_discards_partial_line_and_publishes_only_on_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            library = base / "library"
            drafts = base / "drafts"
            library.mkdir()
            drafts.mkdir(mode=0o700)
            draft = drafts / ("a" * 32)
            draft.mkdir(mode=0o700)
            cap = Capture(draft)
            cap.set_resolution(800, 600)
            cap.record_key(1, 97)
            cap.record_key(0, 97)
            cap.fp.write('{"t": 11')
            cap.fp.close()
            studio = Studio(MultiViewServer(), [], library, drafts)
            entries = studio.action({"action": "drafts"})["drafts"]
            self.assertEqual(entries[0]["status"], "interrupted")
            self.assertEqual(entries[0]["events"], 2)
            self.assertFalse(list(library.glob("*/*.py")))
            result = studio.action({"action":"save","draft": draft.name,"title":"Recovered"})
            home = library / result["workflow"]
            self.assertTrue((home / (home.name + ".py")).exists())
            self.assertTrue((home / (home.name + ".robot")).exists())
            self.assertFalse(draft.exists())
            self.assertEqual(len(read_events(home / "events.jsonl")), 2)

    def test_keypad_pause_masks_clicks_and_reconstructs_review_metadata(self):
        with tempfile.TemporaryDirectory() as location:
            base = Path(location).resolve()
            library = base / "library"
            library.mkdir()
            studio = Studio(MultiViewServer(), [], library, base / "drafts")
            draft = studio.drafts / ("b" * 32)
            draft.mkdir(mode=0o700)
            cap = Capture(draft)
            studio.capture = cap
            cap.set_resolution(800, 600)
            self.assertEqual(studio.action({"action": "keypad", "name": "secure_pin",
                "frame": [800, 600], "box": [10, 20, 30, 40]})["phase"], "paused")
            cap.record_pointer(1, 15, 24)
            cap.record_pointer(0, 15, 24)
            self.assertEqual([e["type"] for e in cap.events], ["virtual_keyboard_pause"])
            studio.action({"action": "resume"})
            result = studio.action({"action":"ocr","name":"signed_in", "frame":[800,600],
                "box":[100,120,150,25],"confidence":0.86,"retries":7,"language":"en",
                "expected":"","masked":True,"var":"EXPECTED_NAME","add":True})
            self.assertEqual(result["verdict"], "masked")
            cap.fp.close()
            studio.capture = None
            result = studio.action({"action":"save","draft": draft.name,"title":"Private keypad",
                "description":"Review-safe sample", "tags":"demo, test", "preconditions":"Signed in"})
            home = library / result["workflow"]
            meta = json.loads((home / "meta.json").read_text())
            self.assertEqual(meta["virtual_keyboards"][0]["bbox"], [10,20,30,40])
            self.assertEqual(meta["ocr_regions"][0]["retries"], 7)
            self.assertEqual(meta["credentials"][0]["env"], "RPA_VAR_EXPECTED_NAME")
            replay = (home / (home.name + ".py")).read_text()
            self.assertIn("wait_for_virtual_keyboard_input('secure_pin'", replay)
            self.assertEqual(meta["description"], "Review-safe sample")
            self.assertIn(r"Review-safe\ sample", (home / (home.name + ".robot")).read_text())


@unittest.skipUnless(os.name == "posix", "Private workspaces use POSIX locks.")
class ControlTests(unittest.TestCase):
    def test_mcp_denies_mutation_only_for_taken_sandbox(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "agent"
            service = isolated.Isolated({"RPA_ISOLATED_ROOT": str(root)}, "test")
            agents = [json.loads(service.create(name)["result"]["content"][0]["text"]) for name in ("one","two")]

            def dispatch(n, tool):
                values = {key: agents[n][key] for key in ("sandbox_id","sandbox_token")}
                return service.dispatch({"jsonrpc":"2.0","id":n,"method":"tools/call",
                    "params":{"name":tool,"arguments":values}})

            ws = service.workspaces / agents[0]["sandbox_id"]
            before = epoch(ws)
            self.assertEqual(set_owner(ws, True)["control_owner"],"human")
            with patch.object(service,"forward",return_value=isolated.tool_result({"status":"running"})) as forward:
                denied = dispatch(0,"rpa_record_input")["result"]
                self.assertTrue(denied["isError"])
                self.assertEqual(json.loads(denied["content"][0]["text"])["status"],"human_control")
                forward.assert_not_called()
                self.assertFalse(dispatch(1,"rpa_record_input")["result"]["isError"])
                stat = json.loads(dispatch(0,"rpa_sandbox_status")["result"]["content"][0]["text"])
                self.assertTrue(stat["human_control"])
            set_owner(ws, False)
            self.assertFalse(status(ws)["human_control"])
            with self.assertRaises(HumanControl), input_guard(ws, before):
                self.fail("A previous replay may not auto-resume.")

    def test_replay_stops_before_sending_next_input_and_releases_held_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            project = root / "agent"
            project.mkdir(mode=0o700)
            # The tiny program calls the same _send path as a connected recorder.
            # Its local socket only returns bytes so this proof can be deterministic.
            program = root / "case.py"
            program.write_text("""
import os, socket, struct
import rfb_client as vnc
from human_control import set_owner
vnc._sock, output = socket.socketpair()
vnc._operator_guard[2] = True
vnc.key_down(65)
set_owner(os.environ["RPA_OPERATOR_WORKSPACE"], True)
try:
    vnc.key_down(66)
finally:
    output.settimeout(.2)
    frames = output.recv(16)
    assert len(frames) == 16
    assert frames[:8] == struct.pack(">BBHI", 4, 1, 0, 65)
    assert frames[8:] == struct.pack(">BBHI", 4, 0, 0, 65)
    try:
        assert not output.recv(8)
    except TimeoutError:
        pass
""")
            run = subprocess.run([sys.executable, str(ROOT / "sample-rpa/gui_recorder-v7.py"), "--exec-replay", str(program)],
                env={**os.environ, "RPA_OPERATOR_WORKSPACE":str(project), "RPA_OPERATOR_EPOCH":epoch(project),
                     "PYTHONPATH":str(CORE)}, capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode,75,run.stderr)
            self.assertTrue(status(project)["human_control"])
