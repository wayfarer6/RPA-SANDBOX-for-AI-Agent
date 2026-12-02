from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch
import json
import stat
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"integrations/rpa-mcp"),str(ROOT/"sample-rpa")]
import sandbox_runtime as rt


class GPUDeviceTests(TestCase):
    def test_mesa_enumerates_pci_amd_intel_not_first_render_node(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            drm=root/"drm"
            drm.mkdir()
            dev=root/"dev"
            dev.mkdir()
            for i,(vendor,model) in enumerate((("8086","1234"),("1002","1638"),("10de","4321"))):
                pci=root/f"0000:0{i}:00.0"
                pci.mkdir()
                (pci/"vendor").write_text("0x"+vendor)
                (pci/"device").write_text("0x"+model)
                entry=drm/f"renderD{128+i}"
                entry.mkdir()
                (entry/"device").symlink_to(pci)
            real_stat=Path.stat
            def fake_stat(path,*args,**kwargs):
                if path.parent==dev:
                    return SimpleNamespace(st_mode=stat.S_IFCHR,st_gid=107)
                return real_stat(path,*args,**kwargs)
            with patch.object(Path,"stat",fake_stat),patch.object(rt.sys,"platform","linux"):
                items=rt.gpu_inventory("docker","mesa",sys_drm=drm,dev_drm=dev)
            self.assertEqual(len(items),2)
            with self.assertRaisesRegex(ValueError,"Several"):
                rt.select_gpu("docker","mesa",devices=items)
            amd=rt.select_gpu("docker","mesa","drm-0000:01:00.0",devices=items)
            self.assertEqual(amd["render_node"],str(dev/"renderD129"))
            self.assertEqual(amd["render_group"],"107")

    def test_nvidia_inventory_uses_uuid_not_index(self):
        gpu="GPU-11223344-5566-7788-99aa-bbccddeeff00"
        with (patch.object(rt.sys,"platform","linux"), patch.object(rt.shutil,"which",return_value="/usr/bin/nvidia-smi"),
              patch.object(rt.subprocess,"run",return_value=SimpleNamespace(stdout=f"1, {gpu}, NVIDIA Example\n"))):
            item=rt.gpu_inventory("docker","nvidia")[0]
        self.assertEqual((item["id"],item["index"]),(gpu,"1"))

    def test_cpu_legacy_unknown_and_sole_device(self):
        dev={"id":"drm-0000:00:01.0","mode":"mesa","name":"AMD Radeon"}
        self.assertIsNone(rt.select_gpu("podman","cpu",devices=[]))
        with self.assertRaisesRegex(ValueError,"only"):
            rt.select_gpu("podman","cpu",dev["id"],devices=[dev])
        self.assertEqual(rt.select_gpu("podman","mesa",devices=[dev]),dev)
        with self.assertRaisesRegex(ValueError,"unavailable"):
            rt.select_gpu("podman","mesa","drm-0000:00:02.0",devices=[dev])
        with self.assertRaisesRegex(ValueError,"reported"):
            rt.select_gpu("podman","mesa","/dev/dri/renderD129",devices=[dev])

    def test_docker_cdi_recipe_keeps_existing_service_and_other_engines(self):
        template = (ROOT / "test_environment/Container/ubuntu/compose.yml").read_text(encoding="utf-8")
        with patch.object(rt, "docker_nvidia_uses_cdi", return_value=True):
            self.assertEqual(rt.compose_recipe(template, docker=True, mode="nvidia"), template)
            self.assertIn('RPA_DOCKER_NVIDIA_CDI', template)
            self.assertNotIn('driver: nvidia', template)
        with patch.object(rt, "docker_nvidia_uses_cdi", return_value=False):
            legacy = rt.compose_recipe(template, docker=True, mode="nvidia")
            self.assertIn('  nvidia:\n', legacy)
            self.assertIn('driver: nvidia', legacy)
            self.assertNotIn('RPA_DOCKER_NVIDIA_CDI', legacy)
            self.assertIn('RPA_NVIDIA_CDI', legacy)
            self.assertEqual(rt.compose_recipe(template, docker=False, mode="nvidia"), template)
            self.assertEqual(rt.compose_recipe(template, docker=True, mode="cpu"), template)

    def test_saved_device_does_not_silently_switch(self):
        with TemporaryDirectory() as root:
            root=Path(root)
            rt.write_json(root/"config/sandbox.json",{"gpu_pins":{"podman:mesa":"drm-0000:00:01.0"}})
            with (patch.object(rt,"gpu_inventory",return_value=[{"id":"drm-0000:00:02.0"}]),
                  patch.object(rt,"compose") as compose):
                with self.assertRaisesRegex(ValueError,"unavailable"):
                    rt._manage(root,"start","podman","mesa")
                compose.assert_not_called()


if __name__=="__main__":
    main()
