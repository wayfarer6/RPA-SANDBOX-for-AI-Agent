import mailbox
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import mail_demo as m
import office_demo as d


class MailTests(unittest.TestCase):
    def test_two_unread_fixtures_and_nondeliverable_addresses(self):
        with TemporaryDirectory() as v:
            d.prepare(Path(v))
            with_mail = mailbox.mbox(Path(v)/"demo-inbox.mbox", create=False)
            try:
                self.assertEqual(len(with_mail), 3)
                self.assertEqual({msg["Subject"] for msg in with_mail if "R" not in msg["Status"]},
                                 {m.REQUEST, m.DIGEST})
                for msg in with_mail:
                    self.assertIn("@example.invalid", str(msg["To"]))
                    self.assertIn("@example.invalid", str(msg["From"]))
            finally:
                with_mail.close()

    def test_overlap_boundaries_and_transparent_event(self):
        start = datetime(2026,12,3,10,15,tzinfo=d.SEOUL)
        events = d.calendar_items(d.FIXTURES/"calendar.ics")
        duration = timedelta(minutes=30)
        self.assertEqual(m.reply_plan(events,start,start+duration),
                         (["Fixture review"],start+timedelta(minutes=15)))
        free = start+timedelta(minutes=15)
        self.assertEqual(m.reply_plan(events,free,free+duration),([],free))

    def test_driver_uses_save_draft_not_send_and_checks_outbox(self):
        class DemoScreen:
            steps = []
            frames = iter([[],[m.REQUEST,m.DIGEST],[]])
            def frame(self, _):
                return {"lines":[{"text":s,"confidence":.99} for s in next(self.frames)]}
            def __getattr__(self, action):
                return lambda *args, **kwargs: self.steps.append((action,args))
        screen = DemoScreen()
        with patch("office_demo.export_calendar",return_value=d.FIXTURES/"calendar.ics"):
            m.run(screen,Path("."),"/unused","stub")
        clicks = [args[0] for action,args in screen.steps if action=="click"]
        self.assertIn("Save Draft", clicks)
        self.assertIn("Outbox", clicks)
        self.assertFalse(any("send" in item.casefold() for item in clicks))
        self.assertIn(("key",(d.CTRL,"r")),screen.steps)
        self.assertTrue(any("10:30 to 11:00 KST" in args[0] for action,args in screen.steps if action=="text"))


if __name__ == "__main__":
    unittest.main()
