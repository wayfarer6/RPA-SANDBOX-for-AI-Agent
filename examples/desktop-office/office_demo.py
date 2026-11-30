"""RPA Sandbox MCP office demo. Run in a dedicated synthetic workspace."""
import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import subprocess
from threading import Thread
import time
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile
from zoneinfo import ZoneInfo

FIXTURES = Path(__file__).with_name("fixtures")
CTRL, SHIFT, ALT, ENTER, ESC, HOME, END, TAB = (
    0xffe3, 0xffe1, 0xffe9, 0xff0d, 0xff1b, 0xff50, 0xff57, 0xff09
)
W, H = 1920, 1080
WRITER_TEXT = "RPA Sandbox Writer demo"
EDIT_TEXT = "Verified edit in the copied document"
SEOUL = ZoneInfo("Asia/Seoul")
TEST_CALENDAR = "RPA Demo Local"
NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
    "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
    "number": "urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0",
}


class MCP:
    def __init__(self, package, work, host, port):
        env = dict(os.environ, RPA_WORKSPACE=str(work), RPA_RECORDINGS_DIR=str(work / "recordings"),
                   RPA_VNC_HOST=host, RPA_VNC_PORT=str(port))
        self.p = subprocess.Popen([os.sys.executable, str(package / "server/server.py")],
                                  env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, encoding="utf-8")
        self.lines = queue.Queue()
        self.n = 0
        Thread(target=self._read, daemon=True).start()

    def _read(self):
        try:
            for line in self.p.stdout:
                self.lines.put(line)
        finally:
            self.lines.put(None)

    def send(self, method, params, notify=False):
        request = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            self.n += 1
            request["id"] = self.n
        self.p.stdin.write(json.dumps(request) + "\n")
        self.p.stdin.flush()
        if not notify:
            deadline = time.monotonic() + 120
            while True:
                try:
                    line = self.lines.get(timeout=max(0, deadline - time.monotonic()))
                except queue.Empty as exc:
                    raise TimeoutError(f"MCP response timed out: {method}") from exc
                if line is None:
                    raise RuntimeError("MCP server exited")
                response = json.loads(line)
                if response.get("id") == self.n:
                    if "error" in response:
                        raise RuntimeError(str(response["error"]))
                    return response["result"]

    def __enter__(self):
        try:
            self.send("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                     "clientInfo": {"name": "office-demo", "version": "1"}})
            self.send("notifications/initialized", {}, notify=True)
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_args):
        self.p.stdin.close()
        try:
            self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.p.stdout.close()

    def call(self, name, /, **args):
        result = self.send("tools/call", {"name": name, "arguments": args})
        blocks = [x["text"] for x in result["content"] if x["type"] == "text"]
        if result.get("isError"):
            raise RuntimeError(f"{name}: {' '.join(blocks)}")
        return json.loads(blocks[0]) if blocks else {}


def normalized(s):
    return " ".join(re.findall(r"[\w]+", s.casefold()))


class Screen:
    def __init__(self, mcp, session):
        self.mcp, self.session = mcp, session

    def do(self, action, **args):
        self.mcp.call("rpa_record_input", session_id=self.session, action=action, **args)

    def key(self, *keys):
        self.do("key", keys=[ord(k) if isinstance(k, str) else k for k in keys])

    def text(self, value):
        self.do("text", text=value)

    def frame(self, bbox=None):
        args = {"bbox": bbox} if bbox is not None else {}
        result = self.mcp.call("rpa_record_screen", session_id=self.session, languages=["en"], **args)
        if (result["width"], result["height"]) != (W, H):
            raise RuntimeError("Expected 1920x1080 VNC framebuffer at 100% scale")
        return result

    def locate(self, label, *, bbox=None, exact=True, timeout=18):
        deadline = time.monotonic() + timeout
        needle = normalized(label)
        if not needle:
            raise ValueError("Empty screen label")
        while True:
            s = self.frame(bbox)
            hits = []
            for item in s["lines"]:
                value = normalized(item["text"])
                same = value == needle if exact else f" {needle} " in f" {value} "
                if same and len(item["xyxy"]) == 4 and item["confidence"] >= .70:
                    hits.append(item)
            if len(hits) == 1:
                x0, y0 = s["bbox"][:2]
                x1, y1, x2, y2 = hits[0]["xyxy"]
                return s["frame_id"], [x0+x1, y0+y1, max(x2-x1, 1), max(y2-y1, 1)]
            if len(hits) > 1:
                raise RuntimeError(f"Ambiguous on-screen label: {label}. Narrow the capture region.")
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Missing on-screen label: {label}")
            time.sleep(.35)

    def click(self, label, *, button=1, bbox=None, exact=True):
        _, (x,y,w,h) = self.locate(label, bbox=bbox, exact=exact)
        self.do("click", x=x+w//2, y=y+h//2, button=button)

    def check(self, label, name, *, bbox=None, exact=True):
        fid, (x,y,w,h) = self.locate(label, bbox=bbox, exact=exact)
        x1,y1,x2,y2=max(x-14,0),max(y-8,0),min(x+w+14,W),min(y+h+8,H)
        self.mcp.call("rpa_record_save_region", session_id=self.session, frame_id=fid, kind="ocr",
                      name=name, expected_text=label, bbox=[x1,y1,x2-x1,y2-y1], languages=["en"])

    def wait(self, label, **kwargs):
        self.locate(label, **kwargs)

    def file_dialog(self, action, timeout=18):
        """Require a native GTK file chooser and the requested action button."""
        deadline = time.monotonic() + timeout
        while True:
            frame = self.frame()
            lines = []
            for item in frame["lines"]:
                box = item.get("xyxy") or []
                if len(box) == 4 and item.get("confidence", 0) >= .65:
                    x1, y1, x2, y2 = box
                    lines.append((normalized(item["text"]), (x1+x2)//2, (y1+y2)//2))
            # Top-level menu items are not evidence. Require a file chooser
            # marker as well as the bottom action, or the dialog title + Name.
            chooser = any(label.startswith("other locations") and x < W*.39 and 145 < y < H*.70
                          for label,x,y in lines)
            name_field = any(label == "name" and x < W*.46 and 105 < y < H*.40
                             for label,x,y in lines)
            button = any(label == action and W*.60 < x < W*.95 and H*.67 < y < H*.99
                         for label,x,y in lines)
            title = any(label in {action, action+" as"} and W*.37 < x < W*.63 and 90 < y < H*.42
                        for label,x,y in lines)
            if (chooser and button) or (action == "save" and title and name_field):
                return
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Did not verify the native {action} file chooser")
            time.sleep(.35)

    def dismiss_tip(self):
        """Dismiss only the recognized LibreOffice Tip of the Day dialog."""
        frame = self.frame([580,385,770,335])
        text = normalized(" ".join(item["text"] for item in frame["lines"] if item.get("confidence", 0) >= .65))
        if "did you know" in text and ("show tips on startup" in text or "tip of the day" in text):
            self.key(ESC)
            time.sleep(.35)

    def open_file(self, path):
        self.dismiss_tip()
        self.key(CTRL, "o")
        self.file_dialog("open")
        self.key(CTRL, "l")
        self.text(path)
        self.key(ENTER)

    def save_file(self, path, *, copy=False):
        self.dismiss_tip()
        if copy:
            # Use the visible native command. Some VNC layouts do not deliver
            # the Ctrl+Shift shortcut to LibreOffice.
            self.key(ALT, "f")
            time.sleep(.4)
            self.click("Save As", bbox=[0,95,710,465])
        else:
            self.key(CTRL, "s")
        self.file_dialog("save")
        self.key(CTRL, "a")
        self.text(path)
        self.key(ENTER)


def odf(path):
    with ZipFile(path) as f:
        return ET.fromstring(f.read("content.xml")), ET.fromstring(f.read("styles.xml"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def output_ready(path):
    for _ in range(30):
        if path.is_file():
            try:
                with ZipFile(path) as f:
                    f.getinfo("content.xml")
                return
            except (OSError, ValueError, KeyError, BadZipFile):
                pass
        time.sleep(.4)
    raise RuntimeError(f"Missing or incomplete document: {path.name}")


def verify_writer(path, edited):
    root, _ = odf(path)
    lines = ["".join(p.itertext()) for p in root.findall(".//text:p", NS)]
    expected = [WRITER_TEXT] + ([EDIT_TEXT] if edited else [])
    if lines != expected:
        raise RuntimeError(f"Unexpected document paragraphs: {lines!r}")


def verify_calc(path):
    root, styles = odf(path)
    table = root.find(".//table:table", NS)
    if table is None:
        raise RuntimeError("Calc sheet missing")
    ns = lambda prefix, name: f"{{{NS[prefix]}}}{name}"
    rows = []
    for row in table.findall("table:table-row", NS):
        rows.extend([row] * min(5, int(row.get(ns("table", "number-rows-repeated"), "1"))))
        if len(rows) >= 5:
            break
    cells = []
    for cell in rows[4].findall("table:table-cell", NS):
        cells.extend([cell] * min(2, int(cell.get(ns("table", "number-columns-repeated"), "1"))))
        if len(cells) >= 2:
            break
    b5 = cells[1]
    if float(b5.get(ns("office", "value"), "nan")) != 1615:
        raise RuntimeError("B5 does not contain the independently expected total 1615")
    name = b5.get(ns("table", "style-name"))
    def table_style(key):
        return next((s for t in (root, styles) for s in t.findall(".//style:style", NS)
                     if s.get(ns("style", "name")) == key), None)
    chain, seen = [], set()
    while name and name not in seen:
        seen.add(name)
        style = table_style(name)
        if style is None:
            break
        chain.append(style)
        name = style.get(ns("style", "parent-style-name"))
    text_styles = (s.find("style:text-properties", NS) for s in chain)
    weight = next((s.get(ns("fo","font-weight")) for s in text_styles
                   if s is not None and s.get(ns("fo","font-weight"))), None)
    fmt = next((s.get(ns("style","data-style-name")) for s in chain
                if s.get(ns("style","data-style-name"))), None)
    num_style = next((s for t in (root, styles) for s in t.findall(".//number:number-style", NS)
                      if s.get(ns("style","name")) == fmt), None)
    num = num_style.find("number:number", NS) if num_style is not None else None
    if weight != "bold" or num is None or num.get(ns("number","grouping")) != "true":
        raise RuntimeError("B5 lost the bold or numeric grouping format")


def writer(s, work, guest, edit):
    target = work / ("writer-edited.odt" if edit else "writer-created.odt")
    if target.exists():
        raise RuntimeError(f"{target.name} already exists; choose a clean workspace")
    source = work / "writer-created.odt"
    title = [530,18,900,85]
    s.dismiss_tip()
    s.wait("Writer", bbox=title, exact=False)
    # Do not toggle an already-maximized window.
    if edit:
        verify_writer(source, False)
        before = sha(source)
        s.open_file(f"{guest}/{source.name}")
        s.check(WRITER_TEXT, "writer-source-visible")
        s.key(CTRL, END)
        s.key(ENTER)
        s.text(EDIT_TEXT)
    else:
        s.key(CTRL, "n")
        s.wait("Writer", bbox=title, exact=False)
        s.text(WRITER_TEXT)
    s.check(EDIT_TEXT if edit else WRITER_TEXT, "writer-edited" if edit else "writer-text")
    s.save_file(f"{guest}/{target.name}", copy=edit)
    output_ready(target)
    verify_writer(target, edit)
    s.key(CTRL, "w")
    s.open_file(f"{guest}/{target.name}")
    s.check(EDIT_TEXT if edit else WRITER_TEXT, "writer-reopened")
    if edit and sha(source) != before:
        raise RuntimeError("The original Writer document has changed")


def calc(s, work, guest):
    base, target = work / "monthly-demo.ods", work / "monthly-verified.ods"
    if not base.is_file() or target.exists():
        raise RuntimeError("Prepare monthly-demo.ods and use a clean output path")
    before = sha(base)
    s.wait("Calc", bbox=[530,18,900,85], exact=False)
    s.open_file(f"{guest}/{base.name}")
    s.check("RPA Monthly Demo", "calc-fixture")
    # Open the native submenu to avoid matching both the command-search input
    # and its result row. Move to the submenu label, then click the menu entry.
    s.click("Tools", bbox=[0,20,720,105])
    _, (x, y, w, h) = s.locate("Macros", bbox=[230,50,710,580])
    s.do("move", x=x+w//2, y=y+h//2)
    s.click("Run Macro", bbox=[250,65,1000,650], exact=False)
    # The demo's dedicated profile has a user macro named monthly_total.
    for label in ("My Macros", "monthly_total", "run_monthly_total"):
        s.click(label)
    s.click("Run")
    s.check("1,615", "macro-total", exact=False)
    s.save_file(f"{guest}/{target.name}", copy=True)
    output_ready(target)
    verify_calc(target)
    if sha(base) != before:
        raise RuntimeError("The original Calc fixture has changed")
    s.key(CTRL, "w")
    s.open_file(f"{guest}/{target.name}")
    s.check("1,615", "macro-result-reopened", exact=False)


def calendar_items(path):
    # A mature iCalendar parser handles escaping, folding, and embedded VTIMEZONE.
    from icalendar import Calendar
    return Calendar.from_ical(path.read_bytes()).walk("VEVENT")


def seoul(value):
    if isinstance(value, datetime):
        if value.tzinfo is None:
            raise ValueError("Floating times are not supported by this demo")
        return value.astimezone(SEOUL)
    return value


def summarize(path, first, last):
    result = []
    for e in calendar_items(path):
        if e.get("RRULE") or e.get("RDATE") or e.get("RECURRENCE-ID") or e.get("EXDATE"):
            raise ValueError("Recurring events are out of scope for the synthetic demo")
        start = seoul(e.decoded("DTSTART"))
        all_day = not isinstance(start, datetime)
        end = seoul(e.decoded("DTEND")) if "DTEND" in e else start + (timedelta(days=1) if all_day else timedelta())
        day = lambda v: v.date() if isinstance(v, datetime) else v
        # Calendar dates include the requested end date, while event DTEND is exclusive.
        effective_end = end - timedelta(days=1) if all_day else end - timedelta(microseconds=1) if end > start else end
        if day(start) <= last and day(effective_end) >= first:
            result.append({"title":str(e.get("SUMMARY", "")), "start":start.isoformat(),
                           "end":end.isoformat(), "all_day":all_day,
                           "uid":str(e.get("UID", ""))})
    return sorted(result, key=lambda row: (row["start"], row["title"], row["uid"]))


def stage_appointment(path, start, end, title):
    from icalendar import Calendar, Event
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise ValueError("Supply ISO-8601 date-times with explicit offset; end must follow start")
    if not title.strip() or len(title) > 120 or any(ord(c) < 32 for c in title):
        raise ValueError("Use a nonempty short title on one line")
    utc = lambda d: d.astimezone(timezone.utc)
    key = hashlib.sha256(json.dumps([utc(start).isoformat(), utc(end).isoformat(), title],
                                     ensure_ascii=False).encode()).hexdigest()[:24]
    uid = f"rpa-office-{key}@example.invalid"
    calendar = Calendar()
    calendar.add("prodid", "-//RPA Sandbox//Office Demo//EN")
    calendar.add("version", "2.0")
    event = Event()
    for name, value in {"uid":uid,"dtstamp":datetime.now(timezone.utc),"dtstart":utc(start),
                        "dtend":utc(end),"summary":title}.items():
        event.add(name, value)
    calendar.add_component(event)
    with path.open("xb") as f:
        f.write(calendar.to_ical())
    return uid


def export_calendar(s, work, guest, filename):
    path = work / filename
    if path.exists():
        raise RuntimeError("Use a fresh export path")
    s.key(CTRL, "3")
    s.click("RPA Demo", button=3, bbox=[0,80,205,H-80], exact=False)
    s.click("Save As", exact=False, bbox=[0,80,850,H-80])
    s.wait("Save", exact=False)
    s.key(CTRL, "a")
    s.text(f"{guest}/{filename}")
    s.key(ENTER)
    for _ in range(30):
        if path.exists() and path.read_bytes().rstrip().endswith(b"END:VCALENDAR"):
            return path
        time.sleep(.4)
    raise RuntimeError("Evolution did not finish exporting the selected local calendar")


def import_calendar(s, guest_path):
    s.click("File", bbox=[0,0,480,160])
    s.click("Import", exact=False, bbox=[0,50,620,560])
    s.wait("Evolution Import Assistant", exact=False)
    s.click("Forward", exact=False)
    s.click("Import a single file", exact=False)
    s.click("Forward", exact=False)
    s.click("Browse", exact=False)
    s.key(CTRL, "l")
    s.text(guest_path)
    s.key(ENTER)
    s.click("Forward", exact=False)
    # Never use a default calendar. Explicitly select the dedicated local one.
    s.check(TEST_CALENDAR, "local-calendar-target")
    s.click(TEST_CALENDAR)
    s.click("Apply", exact=False)


def prepare(work, profile=None):
    work.mkdir(parents=True, exist_ok=True)
    (work / "recordings").mkdir(exist_ok=True)
    # Write a fixture, not a UI-flow result. ODF 1.2 minimal spreadsheet package.
    table = ET.Element(f"{{{NS['office']}}}document-content", {f"{{{NS['office']}}}version":"1.2"})
    body = ET.SubElement(table, f"{{{NS['office']}}}body")
    sheet = ET.SubElement(ET.SubElement(body, f"{{{NS['office']}}}spreadsheet"), f"{{{NS['table']}}}table",
                          {f"{{{NS['table']}}}name":"Monthly"})
    for name, value in [("RPA Monthly Demo","Amount"),("Alpha",1200),("Beta",340),("Gamma",75),("Total",None)]:
        row = ET.SubElement(sheet, f"{{{NS['table']}}}table-row")
        for v in (name, value):
            cell = ET.SubElement(row,f"{{{NS['table']}}}table-cell")
            if v is None:
                continue
            cell.set(f"{{{NS['office']}}}value-type","float" if type(v) is int else "string")
            if type(v) is int:
                cell.set(f"{{{NS['office']}}}value",str(v))
            ET.SubElement(cell,f"{{{NS['text']}}}p").text = str(v)
    with ZipFile(work / "monthly-demo.ods","x") as f:
        f.writestr("mimetype","application/vnd.oasis.opendocument.spreadsheet")
        f.writestr("content.xml",ET.tostring(table,encoding="utf-8",xml_declaration=True))
        f.writestr("styles.xml",f'<office:document-styles xmlns:office="{NS["office"]}" office:version="1.2"/>')
        f.writestr("META-INF/manifest.xml",'''<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet" manifest:version="1.2"/>
<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>
</manifest:manifest>''')
    with (work / "calendar-fixture.ics").open("xb") as f:
        f.write(FIXTURES.joinpath("calendar.ics").read_bytes())
    with (work / "demo-inbox.mbox").open("xb") as f:
        f.write(FIXTURES.joinpath("demo-inbox.mbox").read_bytes())
    if profile:
        if profile.exists():
            raise RuntimeError("Use a new disposable LibreOffice profile path")
        dest = profile / "user/Scripts/python"
        dest.mkdir(parents=True)
        (dest / "monthly_total.py").write_bytes(FIXTURES.joinpath("monthly_total.py").read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare","writer-create","writer-edit","calc-macro","calc-sheet","impress-slides","calendar-read","calendar-add","mail-draft"])
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--mcpb-dir", type=Path)
    parser.add_argument("--guest-path", default="/home/rpa/demo")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5900)
    parser.add_argument("--profile", type=Path, help="New dedicated LibreOffice profile path (prepare only)")
    parser.add_argument("--first", type=date.fromisoformat, default=date(2026,12,3))
    parser.add_argument("--last", type=date.fromisoformat, default=date(2026,12,3))
    parser.add_argument("--start", type=datetime.fromisoformat)
    parser.add_argument("--end", type=datetime.fromisoformat)
    parser.add_argument("--title")
    args = parser.parse_args()
    work = args.work.resolve()
    if args.action == "prepare":
        prepare(work, args.profile)
        return
    if not args.mcpb_dir or not (work/"recordings").is_dir():
        parser.error("First prepare the workspace; set --mcpb-dir to the unpacked RPA Sandbox MCPB")
    if not re.fullmatch(r"/[a-zA-Z0-9_./-]+", args.guest_path) or ".." in Path(args.guest_path).parts:
        parser.error("Use a dedicated absolute Linux guest path without spaces")
    if args.first > args.last:
        parser.error("--first must not follow --last")
    if args.action == "calendar-add" and not (args.start and args.end and args.title):
        parser.error("calendar-add needs --start, --end and --title")
    descriptions = {
        "writer-create": "Create, save and reopen a synthetic Writer document.",
        "writer-edit": "Edit a Writer copy, reopen it and confirm the original is unchanged.",
        "calc-macro": "Run the reviewed Python/UNO macro in Calc and verify the saved result.",
        "calc-sheet": "Create and edit a Calc table; reopen it and verify the SUM formula.",
        "impress-slides": "Create, save and reopen two ordered Impress slides.",
        "calendar-read": "Export a local Evolution calendar and verify the fixture's events.",
        "calendar-add": "Add a synthetic appointment to the local Evolution calendar.",
        "mail-draft": "Read synthetic Evolution mail and save and reopen a local draft without sending.",
    }
    guest = args.guest_path.rstrip("/")
    with MCP(args.mcpb_dir.resolve(), work, args.host, args.port) as mcp:
        print("Tools available:",len(mcp.send("tools/list",{})["tools"]))
        session = mcp.call("rpa_record_start", title=args.action, description="MCP-based: RPA Sandbox MCP (VNC + OCR). " + descriptions[args.action],
                           target_app=("Evolution" if args.action.startswith(("calendar","mail")) else
                                       "LibreOffice Impress" if args.action.startswith("impress") else
                                       "LibreOffice Calc" if args.action.startswith("calc") else "LibreOffice Writer"),
                           preconditions="Dedicated test data; en-US; 1920x1080 at 100%; target app maximized",
                           browser=False)["session_id"]
        screen = Screen(mcp,session)
        try:
            if args.action in ("writer-create","writer-edit"):
                writer(screen,work,guest,args.action.endswith("edit"))
            elif args.action == "calc-macro":
                calc(screen,work,guest)
            elif args.action in ("calc-sheet", "impress-slides"):
                from gui_office_flows import calc_sheet, impress_slides
                (calc_sheet if args.action == "calc-sheet" else impress_slides)(screen, work, guest)
            elif args.action == "mail-draft":
                from mail_demo import run
                run(screen,work,guest,datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f"))
            else:
                # A fresh name supports safe inspection even after a prior partial recording.
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
                before = export_calendar(screen,work,guest,f"calendar-before-{stamp}.ics")
                if not {"office-demo-timed@example.invalid", "office-demo-allday@example.invalid"} <= {
                    str(e.get("UID")) for e in calendar_items(before)
                }:
                    raise RuntimeError("Selected calendar is missing both required synthetic fixtures")
                if args.action == "calendar-read":
                    print(json.dumps(summarize(before,args.first,args.last),ensure_ascii=False))
                else:
                    name = f"appointment-{stamp}.ics"
                    uid = stage_appointment(work/name,args.start,args.end,args.title)
                    def matches(path):
                        return [e for e in calendar_items(path) if str(e.get("UID")) == uid or
                                (str(e.get("SUMMARY")) == args.title and
                                 seoul(e.decoded("DTSTART")) == seoul(args.start) and
                                 seoul(e.decoded("DTEND")) == seoul(args.end))]
                    existing = matches(before)
                    if not existing:
                        import_calendar(screen,f"{guest}/{name}")
                        after = export_calendar(screen,work,guest,f"calendar-after-{stamp}.ics")
                    else:
                        after = before
                    copies = matches(after)
                    if len(copies) != 1:
                        raise RuntimeError("Expected exactly one matching event in the test calendar")
                    event = copies[0]
                    if (seoul(event.decoded("DTSTART")) != seoul(args.start) or
                        seoul(event.decoded("DTEND")) != seoul(args.end) or
                        str(event.get("SUMMARY")) != args.title or event.get("ATTENDEE")):
                        raise RuntimeError("The appointment was not independently verified once in the test calendar")
                    print("Verified appointment (already existed):" if existing else "Verified new appointment:",uid)
        except Exception:
            print("Workflow failed; any finalized partial recording is diagnostic only. Inspect before retrying.")
            raise
        finally:
            print("Recording:",json.dumps(mcp.call("rpa_record_stop",session_id=session),ensure_ascii=False))


if __name__ == "__main__":
    main()
