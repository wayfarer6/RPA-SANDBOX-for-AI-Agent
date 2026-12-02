"""GPU selection is explicit, scoped and carried through both MCP transports."""
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrations/rpa-mcp"))
sys.path.insert(0, str(ROOT / "sample-rpa"))
import isolated
import sandbox_runtime

spec = importlib.util.spec_from_file_location("gpu_gateway", ROOT / "vps/gateway.py")
gateway = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = gateway
spec.loader.exec_module(gateway)


class GraphicsTests(TestCase):
    def test_private_scope_can_start_gpu_only_if_operator_enabled(self):
        with TemporaryDirectory() as folder:
            for policy, requested, expected in (
                    ("cpu", None, "cpu"), ("cpu", "mesa", None),
                    ("mesa", "mesa", "mesa"), ("mesa", "nvidia", None)):
                service = isolated.Isolated({"RPA_ISOLATED_ROOT": str(Path(folder).resolve()),
                                            "RPA_ISOLATED_GRAPHICS": policy,
                                            "RPA_ISOLATED_ENGINE": "podman"}, "test")
                keys = json.loads(service.create("Tester")["result"]["content"][0]["text"])
                credentials = {key: keys[key] for key in ("sandbox_id", "sandbox_token")}
                if requested is not None:
                    credentials["mode"] = requested
                with patch.object(service, "forward", return_value=isolated.tool_result({"status": "running"})) as forward:
                    result = service.dispatch({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": isolated.START, "arguments": credentials}})["result"]
                    self.assertEqual(result["isError"], expected is None)
                    if expected is None:
                        forward.assert_not_called()
                    else:
                        self.assertEqual(forward.call_args.args[2]["params"]["arguments"],
                                         {"engine": "podman", "mode": expected})

    def test_http_gate_accepts_mode_only_when_starting_owned_sandbox(self):
        with TemporaryDirectory() as folder:
            profile = gateway.Profile.isolated(sys.executable, __file__, folder, graphics="mesa")
            self.assertEqual(profile.env["RPA_ISOLATED_GRAPHICS"], "mesa")
            creds = {"sandbox_id": "33960567-14f4-4f3b-bd8e-80ab30387f8b", "sandbox_token": "a" * 43}
            self.assertTrue(profile.accepts(isolated.START, {**creds, "mode": "mesa"}))
            self.assertFalse(profile.accepts(isolated.START, {**creds, "mode": "bogus"}))
            self.assertFalse(profile.accepts(isolated.START, {**creds, "engine": "podman"}))
            self.assertFalse(profile.accepts(isolated.START,
                             {"action": "allocate", "agent_name": "Tester", "mode": "mesa"}))

    def test_gpu_status_and_live_view_use_active_mode_and_dispose_cleans_old_projects(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for mode in ("cpu", "mesa"):
                (root / "sandbox" / "volumes" / "podman" / mode / "home").mkdir(parents=True)
            sandbox_runtime.write_json(root / "config/sandbox.json",
                                       {"status": "running", "mode": "mesa", "engine": "podman"})
            with patch.object(sandbox_runtime, "compose", return_value=("127.0.0.1", 5901, "test")) as compose:
                sandbox_runtime.live_connection_info(root)
                self.assertEqual(compose.call_args.kwargs, {"engine": "podman", "mode": "mesa", "live": True})
                compose.return_value = {"status": "running", "mode": "mesa"}
                self.assertEqual(sandbox_runtime._manage(root, "status", "podman")["mode"], "mesa")
                sandbox_runtime._manage(root, "dispose", "podman")
                self.assertEqual([c.kwargs["mode"] for c in compose.call_args_list[-2:]], ["cpu", "mesa"])

    def test_mac_selects_podman_mesa_not_docker_or_nvidia(self):
        with patch.object(sandbox_runtime.sys, "platform", "darwin"):
            self.assertIsNone(sandbox_runtime.graphics_platform_error("podman", "mesa"))
            self.assertIsNotNone(sandbox_runtime.graphics_platform_error("docker", "mesa"))
            self.assertIsNotNone(sandbox_runtime.graphics_platform_error("podman", "nvidia"))


if __name__ == "__main__":
    main()
