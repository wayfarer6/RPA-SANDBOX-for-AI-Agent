import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.name == "posix", "POSIX launcher")
class OpenBotLauncherTest(unittest.TestCase):
    def test_fresh_install_and_discovery(self):
        installer = Path(__file__).resolve().parents[1] / "integrations/rpa-mcp/install-openbot.sh"
        with tempfile.TemporaryDirectory(prefix="openbot test ") as home:
            env = {"HOME": home, "PATH": os.environ["PATH"]}
            subprocess.run(["sh", installer], env=env, check=True, capture_output=True)
            launcher = Path(home) / ".local/bin/rpa-sandbox-mcp"
            for tool in ("rpa_list_workflows", "rpa_workflow_guide"):
                request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": tool, "arguments": {}}}
                response = subprocess.run([launcher], input=json.dumps(request) + "\n",
                                          env=env, cwd=home, text=True, check=True,
                                          capture_output=True, timeout=30)
                result = json.loads(response.stdout)["result"]
                self.assertFalse(result["isError"], result)
                if tool == "rpa_list_workflows":
                    self.assertEqual(json.loads(result["content"][0]["text"])["workflows"], [])
            again = subprocess.run(["sh", installer], env=env, capture_output=True)
            self.assertNotEqual(again.returncode, 0)

    def test_manual_recording_requires_desktop_and_browser(self):
        import socket
        installer = Path(__file__).resolve().parents[1] / "integrations/rpa-mcp/install-openbot.sh"
        with tempfile.TemporaryDirectory() as home, socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))
            env = {"HOME": home, "PATH": os.environ["PATH"],
                   "RPA_VNC_PORT": str(unused.getsockname()[1])}
            subprocess.run(["sh", installer], env=env, check=True, capture_output=True)
            for extra, expected in [({"browser": False}, "requires browser=true"),
                                    ({}, "Start the configured VNC desktop")]:
                request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": "rpa_record_start",
                                      "arguments": {"open_browser": True, **extra}}}
                response = subprocess.run([Path(home) / ".local/bin/rpa-sandbox-mcp"],
                                          input=json.dumps(request) + "\n", env=env,
                                          text=True, check=True, capture_output=True, timeout=30)
                result = json.loads(response.stdout)["result"]
                self.assertTrue(result["isError"])
                self.assertIn(expected, result["content"][0]["text"])
