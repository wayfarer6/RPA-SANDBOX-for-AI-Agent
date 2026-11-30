"""Drive an isolated Nextcloud Mail demo with VNC and local OCR, not a Mail API."""
import argparse
from pathlib import Path
import re
import sys
import time

from nextcloud_gui_demo import VNC, default_rows, normal, validate_root

LAB_ROOT = "http://host.containers.internal:18087"
ADDRESS = "rpa-test@example.invalid"
SEED = re.compile(r"RPA DEMO [0-9a-f]{8}", re.ASCII)
STAGES = ("open", "read", "search", "compose", "draft", "reply", "forward", "star", "unread", "archive", "trash")
NAV = (0, 155, 570, 1060)
LIST = (265, 190, 965, 1060)
DETAIL = (605, 185, 1915, 1060)
TOP = (200, 95, 1750, 235)
COMPOSER = (435, 186, 1915, 1060)
BODY = "RPA sandbox fixture. No real correspondence."

class Mail(VNC):
    def check_auth(self, frame):
        if self.root != LAB_ROOT:
            return super().check_auth(frame)
        bar = re.compile(r"^(?:not secure[ :]+)?(?:http://)?host\.containers\.internal:18087(?:/[A-Za-z0-9_?=&#.%/+-]*)?$", re.I)
        if not any(bar.fullmatch(i.get("text", "").strip()) for i in frame["lines"]
                   if i.get("confidence", 0) >= .64 and len(i.get("xyxy",[])) == 4
                   and 90 <= i["xyxy"][1] <= 137):
            return False
        if any(label in ("log in", "username or email", "password", "untrusted domain",
                         "unable to connect", "having trouble finding that site")
               for label,(_,y,_,_) in default_rows(frame) if y > 150):
            raise RuntimeError("Browser is not in an authenticated lab; no action taken")
        return True

    def goto(self, app):
        if self.root != LAB_ROOT:
            return super().goto(app)
        from office_demo import CTRL, ENTER
        destination = self.root + "/apps/mail/"
        self.s.key(CTRL, "l")
        time.sleep(.6)
        self.s.text(destination)
        time.sleep(.6)
        if not self.check_auth(self.s.frame()):
            raise RuntimeError("Loopback SSH tunnel address was not verified; not submitting")
        self.s.key(ENTER)

    def any(self, labels, area, *, timeout=15, click=False):
        """Check alternatives by priority, never choose between duplicate matches."""
        x1,y1,x2,y2 = area
        end = time.monotonic() + timeout
        while True:
            f = self.s.frame()
            if self.check_auth(f):
                rows = [(label, box) for label,box in default_rows(f)
                        if x1 <= (box[0]+box[2])/2 <= x2 and y1 <= (box[1]+box[3])/2 <= y2]
                for expected in map(normal, labels):
                    matches = [box for label,box in rows if label == expected]
                    if len(matches) > 1:
                        raise RuntimeError(f"Ambiguous Mail control: {expected}")
                    if matches:
                        a,b,c,d = matches[0]
                        if click:
                            self.s.do("click", x=(a+c)//2, y=(b+d)//2, button=1)
                        return
            if time.monotonic() >= end:
                raise RuntimeError(f"Mail control not verified: {labels}")
            time.sleep(.45)

    def mailbox(self, name):
        self.any((name,), NAV, click=True)

    def verified_account(self):
        # Never target a unified view or an account that is not explicitly an RPA fixture.
        self.any(("RPA Mail Demo", ADDRESS), NAV)
        self.any(("New message", "New mail", "Compose"), NAV)

    def open_seed(self, subject):
        self.mailbox("Inbox")
        self.any((subject,), LIST, click=True)
        self.any((subject,), DETAIL)

    def require_only_fixture_recipient(self):
        frame = self.s.frame()
        if not self.check_auth(frame):
            raise RuntimeError("Browser origin not verified before send")
        pattern = re.compile(r"[A-Z0-9._+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.I)
        visible = set()
        for line in frame["lines"]:
            xy = line.get("xyxy") or []
            if len(xy) == 4 and xy[0] >= 400 and xy[1] >= 165 and line.get("confidence",0) >= .64:
                visible.update(address.casefold() for address in pattern.findall(line["text"]))
        if visible != {ADDRESS}:
            raise RuntimeError("Recipient not uniquely verified as the synthetic fixture")

    def click_menu(self):
        # No blind click on icon-only menus. Enable accessible labels via a layout
        # profile or use a visible named action; unsupported layouts fail closed.
        self.any(("More actions", "Message actions", "More"), DETAIL, click=True)

    def composer(self, mode, subject):
        if mode in ("compose", "draft"):
            self.any(("New message", "New mail", "Compose"), NAV, click=True)
        elif mode == "reply":
            self.any(("Reply", "Reply to sender"), DETAIL, click=True)
        elif mode == "forward":
            try:
                self.any(("Forward",), DETAIL, timeout=2, click=True)
            except RuntimeError as err:
                if not str(err).startswith("Mail control not verified:"):
                    raise
                self.click_menu()
                self.any(("Forward",), DETAIL, click=True)
        if mode != "reply":
            from office_demo import ENTER
            self.any(("To", "Recipient", "Recipients", "Add recipient"), COMPOSER, click=True)
            self.s.text(ADDRESS)
            self.s.key(ENTER)
        self.any((ADDRESS,), COMPOSER)
        if mode in ("compose", "draft"):
            self.any(("Subject",), COMPOSER, click=True)
            self.s.text(subject)
        self.any((subject, "Re: "+subject, "Fwd: "+subject, "Fw: "+subject), COMPOSER)
        self.any(("Write a message", "Message body", "Message"), COMPOSER, click=True)
        self.s.text(BODY)
        self.any((BODY,), COMPOSER)
        if mode == "draft":
            self.any(("Save draft", "Save as draft", "Save and close"), COMPOSER, click=True)
            self.mailbox("Drafts")
            self.any((subject,), LIST)
        else:
            self.require_only_fixture_recipient()
            self.any(("Send", "Send message"), COMPOSER, click=True)
            # A toast is necessary but not sufficient: operator also checks IMAP delivery.
            self.any(("Message sent", "Mail sent"), (430,145,1915,1050), timeout=24)

    def stage(self, op, subject):
        self.open("mail")
        self.verified_account()
        if op == "open":
            self.mailbox("Inbox")
        elif op == "search":
            self.any(("Search", "Search mail", "Search messages"), TOP, click=True)
            from office_demo import ENTER
            self.s.text(subject)
            self.s.key(ENTER)
            self.any((subject,), (250,170,1880,1025))
        elif op in ("compose","draft"):
            self.composer(op, subject)
        else:
            self.open_seed(subject)
            if op in ("reply","forward"):
                self.composer(op, subject)
            elif op == "star":
                self.any(("Star", "Add to favorites"), DETAIL, click=True)
                self.any(("Unstar", "Remove from favorites"), DETAIL)
            elif op == "unread":
                self.click_menu()
                self.any(("Mark as unread",), DETAIL, click=True)
                self.click_menu()
                self.any(("Mark as read",), DETAIL)
            elif op == "archive":
                self.click_menu()
                self.any(("Archive", "Archive message"), DETAIL, click=True)
                self.mailbox("Archive")
                self.any((subject,), LIST)
            elif op == "trash":
                self.click_menu()
                self.any(("Move to trash", "Delete message"), DETAIL, click=True)
                self.mailbox("Trash")
                self.any((subject,), LIST)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=STAGES)
    p.add_argument("--subject", required=True, help="Exact unique synthetic subject, RPA DEMO + 8 lowercase hex digits")
    p.add_argument("--root", required=True)
    p.add_argument("--mcpb-dir", type=Path, required=True)
    p.add_argument("--office-driver-dir", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--isolated-ssh-lab", action="store_true", help="Allow fixed SSH fixture origin; no other HTTP")
    p.add_argument("--allow-synthetic-send", action="store_true")
    p.add_argument("--allow-synthetic-trash", action="store_true")
    x = p.parse_args(argv)
    if not SEED.fullmatch(x.subject):
        p.error("A unique synthetic subject is required")
    if x.stage in ("compose","reply","forward") and not (x.allow_synthetic_send and x.isolated_ssh_lab):
        p.error("Sending requires the isolated SSH lab and explicit approval flag")
    if x.stage == "trash" and not (x.allow_synthetic_trash and x.isolated_ssh_lab):
        p.error("Trashing requires the isolated SSH lab and explicit approval flag")
    if x.isolated_ssh_lab and x.root != LAB_ROOT:
        p.error("Isolated mode only accepts the fixed SSH lab origin")
    if x.stage not in ("open","read","search") and not x.isolated_ssh_lab:
        p.error("Mutations are only available in the fixed synthetic SSH lab")
    root = LAB_ROOT if x.isolated_ssh_lab else validate_root(x.root)
    sys.path.insert(0,str(x.office_driver_dir.resolve()))
    from office_demo import MCP, Screen
    with MCP(x.mcpb_dir.resolve(), x.work.resolve(), "127.0.0.1", x.port) as mcp:
        session = mcp.call("rpa_record_start", title="Nextcloud Mail | "+x.stage,
            target_app="Nextcloud", description="MCP-based: RPA Sandbox MCP (VNC + local OCR). Synthetic mail.",
            browser=False)["session_id"]
        try:
            Mail(Screen(mcp,session),root).stage(x.stage,x.subject)
        finally:
            record = mcp.call("rpa_record_stop",session_id=session)
        if not record.get("workflow") or not record.get("events"):
            raise RuntimeError("UI check returned but no native recording was saved")
        print("GUI result:",record["workflow"])
        if x.stage in ("compose","reply","forward"):
            print("Not yet qualified: verify actual fixture delivery independently before publishing.")

if __name__ == "__main__":
    main()
