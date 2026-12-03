import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations/rpa-mcp"))
import guest_dev_runner as runner
from human_control import HumanControl, set_owner


class GuestDevRunnerTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name).resolve()
        self.home = self.root / "sandbox/volumes/docker/cpu/home"
        self.exchange = self.home / "RPA Exchange"
        self.exchange.mkdir(parents=True)
        self.source = self.exchange / "Hello.java"
        self.source.write_text("class Hello {}")
        config = self.root / "config"
        config.mkdir()
        (config / "sandbox.json").write_text('{"status":"running","engine":"docker","mode":"cpu"}')
        self.cid = "a" * 64

    def inspect(self):
        project = "rpa-" + sha256(os.fsencode(self.root)).hexdigest()[:12] + "-cpu"
        return {
            "Id": self.cid, "State": {"Running": True}, "HostConfig": {"Privileged": False},
            "Config": {"Labels": {"com.docker.compose.project": project, "com.docker.compose.service": "cpu"}},
            "Mounts": [{"Type": "bind", "Source": str(self.home), "Destination": "/home/ubuntu"}],
        }

    def test_scope_and_confirm(self):
        with patch.object(runner, "_container") as pick:
            with self.assertRaisesRegex(ValueError, "Confirm"):
                runner.run_java_source(self.root, confirmed=False)
            with self.assertRaisesRegex(ValueError, "authorized profile"):
                runner.run_java_source(self.root, confirmed=True, expected_engine="podman")
            self.source.unlink()
            self.source.symlink_to(self.root / "config/sandbox.json")
            with self.assertRaises(ValueError):
                runner.run_java_source(self.root, confirmed=True)
            pick.assert_not_called()

    def test_take_over_before_or_during_preflight(self):
        set_owner(self.root, True)
        with patch.object(runner, "_container") as pick:
            with self.assertRaises(HumanControl):
                runner.run_java_source(self.root, confirmed=True)
            pick.assert_not_called()
        set_owner(self.root, False)
        def switch_owner(*_):
            set_owner(self.root, True)
            return ["docker"], self.cid
        with patch.object(runner, "_container", side_effect=switch_owner), patch.object(runner.subprocess, "Popen") as start:
            with self.assertRaises(HumanControl):
                runner.run_java_source(self.root, confirmed=True)
            start.assert_not_called()

    def test_engine_identity_and_mounts(self):
        metadata = self.inspect()
        for permutation in ("ok", "wrong-label", "wrong-id", "not-running", "privileged", "host-network", "extra-mount"):
            with self.subTest(permutation=permutation):
                current = json.loads(json.dumps(metadata))
                if permutation == "wrong-label":
                    current["Config"]["Labels"]["com.docker.compose.project"] = "another"
                elif permutation == "wrong-id":
                    current["Id"] = "b" * 64
                elif permutation == "not-running":
                    current["State"]["Running"] = False
                elif permutation == "privileged":
                    current["HostConfig"]["Privileged"] = True
                elif permutation == "host-network":
                    current["HostConfig"]["NetworkMode"] = "host"
                elif permutation == "extra-mount":
                    current["Mounts"].append({"Type": "bind", "Source": "/host", "Destination": "/guest"})
                with patch.object(runner.shutil, "which", return_value="/docker"), patch.object(
                        runner, "_checked_json", side_effect=[self.cid, json.dumps([current])]) as inspect:
                    if permutation == "ok":
                        self.assertEqual(runner._container(self.root, "docker", "cpu")[1], self.cid)
                        self.assertTrue(any("com.docker.compose.service=cpu" in arg
                                            for arg in inspect.call_args_list[0].args[0]))
                    else:
                        with self.assertRaises(ValueError):
                            runner._container(self.root, "docker", "cpu")

    def test_multiple_or_truncated_ids_never_inspect_or_exec(self):
        for output in (self.cid + "\n" + "b" * 64, self.cid[:12], ""):
            with self.subTest(output=output), patch.object(runner.shutil, "which", return_value="/docker"), patch.object(
                    runner, "_checked_json", return_value=output) as query:
                with self.assertRaisesRegex(ValueError, "exactly one"):
                    runner._container(self.root, "docker", "cpu")
                query.assert_called_once()

    def test_fixed_command_does_not_interpolate_source(self):
        class StubProc:
            def __enter__(self):
                return self
            def __exit__(self, *_):
                pass
            def poll(self):
                return 0
        with patch.object(runner, "_container", return_value=(["docker"], self.cid)), patch.object(
                runner.subprocess, "Popen", return_value=StubProc()) as start, patch.object(
                runner, "_communicate", return_value={"exit_code": 0}) as communicate:
            result = runner.run_java_source(self.root, confirmed=True, expected_engine="docker")
            self.assertEqual(result["exit_code"], 0)
            argv = start.call_args.args[0]
            self.assertIn(self.cid, argv)
            self.assertEqual(argv[argv.index("--user") + 1], "ubuntu")
            self.assertIn("--no-new-privs", argv)
            self.assertNotIn("class Hello {}", " ".join(argv))
            self.assertEqual(communicate.call_args.args[1], b"class Hello {}")

    def test_output_is_bounded(self):
        # Test I/O plumbing against a deterministic local process, not a container.
        payload = b"x" * runner.MAX_SOURCE
        program = "import sys; b=sys.stdin.buffer.read(); sys.stdout.buffer.write(b*2)"
        with subprocess.Popen([sys.executable, "-c", program], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
            result = runner._communicate(proc, payload)
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(len(result["output"]), runner.MAX_OUTPUT)
        self.assertTrue(result["output_truncated"])

    @unittest.skipUnless(os.path.isfile("/usr/bin/java") and shutil.which("timeout"), "Java is unavailable")
    def test_fixed_guest_entrypoint_script_smoke(self):
        # Isolated cloud test with built-in harmless source. No engine integration.
        source = b'class Hello {public static void main(String[] args) {System.out.println("guest-run-smoke");}}'
        result = subprocess.run(["timeout", "--kill-after=2s", "25s", "/bin/sh", "-c", runner.GUEST_SCRIPT],
                                input=source, capture_output=True, timeout=30, check=True)
        self.assertEqual(result.stdout, b"guest-run-smoke\n")


if __name__ == "__main__":
    unittest.main()
