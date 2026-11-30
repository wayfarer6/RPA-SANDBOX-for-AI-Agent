import contextlib
import io
import unittest
from nextcloud_mail_rpa import LAB_ROOT, Mail, main

class Checks(unittest.TestCase):
    def reject(self, stage, opts):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            main([stage,"--subject","RPA DEMO 1234abcd","--mcpb-dir",".","--work",".",
                  "--port","1","--office-driver-dir",".",*opts])
        self.assertEqual(e.exception.code, 2)

    def test_writes_require_laboratory(self):
        for stage in ("compose","reply","forward","draft","star","trash"):
            self.reject(stage, ["--root","https://nextcloud.example.invalid","--allow-synthetic-send","--allow-synthetic-trash"])

    def test_send_explicitly_enabled(self):
        for stage in ("compose","reply","forward"):
            self.reject(stage, ["--root",LAB_ROOT,"--isolated-ssh-lab"])

    def test_trash_explicitly_enabled(self):
        self.reject("trash", ["--root",LAB_ROOT,"--isolated-ssh-lab"])

    def test_nonlab_http_rejected(self):
        self.reject("read", ["--root","http://other.example.invalid","--isolated-ssh-lab"])

    def test_origin_ocr_guard(self):
        m=Mail(None, LAB_ROOT)
        def frame(label):
            return {"lines":[{"text":label,"xyxy":[140,101,920,124],"confidence":.99}]}
        self.assertTrue(m.check_auth(frame("host.containers.internal:18087/apps/mail/")))
        self.assertFalse(m.check_auth(frame("evil.example/host.containers.internal:18087")))
        self.assertFalse(m.check_auth(frame("host.containers.internal:18088/apps/mail/")))
