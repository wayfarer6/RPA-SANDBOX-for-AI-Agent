import importlib.util
import json
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from zipfile import ZipFile
import office_demo as d


class OfficeDemoTests(unittest.TestCase):
    def test_prepare_is_exclusive(self):
        with TemporaryDirectory() as v:
            root = Path(v)
            d.prepare(root/"work",root/"profile")
            with ZipFile(root/"work/monthly-demo.ods") as ods:
                self.assertEqual(ods.namelist()[0],"mimetype")
                self.assertIn(b"1200", ods.read("content.xml"))
                self.assertIn(b"RPA Monthly Demo",ods.read("content.xml"))
            self.assertTrue((root/"profile/user/Scripts/python/monthly_total.py").exists())
            with self.assertRaises(FileExistsError):
                d.prepare(root/"work")

    def test_screen_click_uses_fresh_bbox_offset_and_blocks_ambiguity(self):
        line = {"text":"Run", "confidence":.94, "xyxy":[7,11,23,25]}
        class FakeMCP:
            seen = []
            items = [line]
            def call(self,name,**args):
                self.seen.append((name,args))
                if name=="rpa_record_screen":
                    return dict(frame_id="new",width=1920,height=1080,bbox=[50,100,100,100],lines=self.items)
        fake = FakeMCP()
        s = d.Screen(fake,"test")
        s.click("Run",bbox=[50,100,100,100])
        self.assertEqual(fake.seen[-1][1]["x"],65)
        self.assertEqual(fake.seen[-1][1]["y"],118)
        fake.items = [line,line]
        last = len(fake.seen)
        with self.assertRaisesRegex(RuntimeError,"Ambiguous"):
            s.click("Run")
        self.assertEqual(len(fake.seen),last+1)

    def test_checkpoint_name_is_forwarded_in_mcp_arguments(self):
        mcp = d.MCP.__new__(d.MCP)
        calls = []
        def send(method, payload):
            calls.append((method, payload))
            if payload["name"] == "rpa_record_screen":
                result = dict(frame_id="fresh", width=1920, height=1080,
                              bbox=[50,100,100,100],
                              lines=[{"text":"Run","confidence":.94,"xyxy":[7,11,23,25]}])
            else:
                result = {"region": {}}
            return {"content":[{"type":"text","text":json.dumps(result)}]}
        mcp.send = send
        d.Screen(mcp,"test").check("Run","macro-ready",bbox=[50,100,100,100])
        method, payload = calls[-1]
        self.assertEqual(method,"tools/call")
        self.assertEqual(payload["name"],"rpa_record_save_region")
        self.assertEqual(payload["arguments"]["name"],"macro-ready")
        self.assertEqual(payload["arguments"]["frame_id"],"fresh")
        self.assertEqual(payload["arguments"]["bbox"],[43,103,44,30])

    def test_native_file_chooser_detects_controls_outside_old_crop(self):
        def line(text, box):
            return {"text": text, "xyxy": box, "confidence": .99}

        screen = object.__new__(d.Screen)
        screen.frame = lambda: {"lines": [
            line("Save", [900, 130, 960, 146]),
            line("Name:", [400, 168, 455, 190]),
            line("Other Locations", [415, 298, 553, 320]),
            line("Save", [1440, 1000, 1510, 1030]),
        ]}
        screen.file_dialog("save", timeout=0)

        screen.frame = lambda: {"lines": [
            line("Other Locations", [415, 298, 553, 320]),
            line("Open", [1440, 1000, 1510, 1030]),
        ]}
        screen.file_dialog("open", timeout=0)

        screen.frame = lambda: {"lines": [line("Save", [30, 42, 55, 64])]}
        with self.assertRaisesRegex(RuntimeError, "native save file chooser"):
            screen.file_dialog("save", timeout=0)

    def test_tip_dismisses_only_recognized_startup_modal(self):
        screen = object.__new__(d.Screen)
        keys = []
        screen.key = lambda *k: keys.append(k)
        screen.frame = lambda *_: {"lines": [{"text": "Did you know?", "confidence": .95}]}
        screen.dismiss_tip()
        self.assertEqual(keys, [])
        screen.frame = lambda *_: {"lines": [
            {"text": "Did you know?", "confidence": .95},
            {"text": "Show tips on startup", "confidence": .96},
        ]}
        screen.dismiss_tip()
        self.assertEqual(keys, [(d.ESC,)])

    def test_macro_is_bounded_to_demo_and_sets_expected_value_and_style(self):
        spec = importlib.util.spec_from_file_location("macro_sample",d.FIXTURES/"monthly_total.py")
        macro = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(macro)
        marker = SimpleNamespace(String="RPA Monthly Demo")
        target = SimpleNamespace(CharLocale="en-US")
        values = SimpleNamespace(getDataArray=lambda:((1200.0,),(340.0,),(75.0,)))
        sheet = SimpleNamespace(getCellRangeByName={"A1":marker,"B2:B4":values,"B5":target}.__getitem__)
        def add(fmt,locale):
            self.assertEqual((fmt,locale),("#,##0","en-US"))
            return 123
        doc = SimpleNamespace(supportsService=lambda service:True,
                              getSheets=lambda:SimpleNamespace(getByIndex=lambda i:sheet),
                              getNumberFormats=lambda:SimpleNamespace(queryKey=lambda *_:-1,addNew=add))
        macro.XSCRIPTCONTEXT = SimpleNamespace(getDocument=lambda:doc)
        macro.run_monthly_total()
        self.assertEqual((target.Value,target.NumberFormat,target.CharWeight),(1615.0,123,150.0))
        marker.String = "Personal sheet"
        with self.assertRaisesRegex(RuntimeError,"non-demo"):
            macro.run_monthly_total()

    def test_ics_dates_offsets_and_stable_uid(self):
        rows = d.summarize(d.FIXTURES/"calendar.ics",date(2026,12,3),date(2026,12,3))
        self.assertEqual([r["start"] for r in rows],["2026-12-03","2026-12-03T10:00:00+09:00"])
        self.assertEqual(d.summarize(d.FIXTURES/"calendar.ics",date(2026,12,4),date(2026,12,4)),[])
        dt = datetime.fromisoformat
        with TemporaryDirectory() as v:
            a,b=Path(v)/"a.ics", Path(v)/"b.ics"
            u=d.stage_appointment(a,dt("2026-12-03T14:00+09:00"),dt("2026-12-03T14:30+09:00"),"데모, A; B")
            self.assertEqual(u,d.stage_appointment(b,dt("2026-12-03T05:00+00:00"),dt("2026-12-03T05:30+00:00"),"데모, A; B"))
            event=d.calendar_items(a)[0]
            self.assertEqual(str(event["SUMMARY"]),"데모, A; B")
            self.assertNotIn("ATTENDEE",event)
            with self.assertRaises(ValueError):
                d.stage_appointment(Path(v)/"bad.ics",dt("2026-12-03T14:00"),dt("2026-12-03T14:30"),"no timezone")


if __name__ == "__main__":
    unittest.main()
