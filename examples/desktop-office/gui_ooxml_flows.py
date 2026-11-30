"""RPA Sandbox MCP GUI exports of verified samples to DOCX, XLSX and PPTX."""
import argparse
from pathlib import Path, PurePosixPath
import re
from time import sleep

from office_demo import ALT, CTRL, ENTER, MCP, Screen, sha, normalized
from office_formats import WRITER_EDIT, SLIDE_ONE, SLIDE_TWO
from office_ooxml_flows import FORMATS, files, validate_package

LABELS = {
    "writer": ("ODF Text Document", ("Word 2010 365 Document", "Word 2007"), "docx"),
    "calc": ("ODF Spreadsheet", ("Excel 2010 365", "Excel 2007"), "xlsx"),
    "impress": ("ODF Presentation", ("PowerPoint 2007 365", "Office Open XML Presentation"), "pptx"),
}


def guest_dir(value):
    path = PurePosixPath(value)
    if not path.is_absolute() or ".." in path.parts or not re.fullmatch(r"/[a-zA-Z0-9_./-]+",value):
        raise ValueError("use an absolute synthetic guest directory without spaces")
    return path


def choose_export_filter(s, scenario):
    odf, labels, ext = LABELS[scenario]
    s.click(odf, bbox=[890,825,950,160], exact=False)
    # Find the explicit extension in a fresh OCR frame. Never pick a template,
    # auto-play presentation or macro-enabled filter with a similar name.
    frame = s.frame()
    matches = []
    orphans = []
    for row in frame["lines"]:
        if row.get("confidence", 0) < .67 or len(row.get("xyxy", ())) != 4:
            continue
        word = normalized(row["text"])
        if any(term in word.split() for term in ("template","autoplay","vba","macro","enabled")):
            continue
        for rank, label in enumerate(labels):
            if f" {label.casefold()} " not in f" {word} ":
                continue
            if ext in word.split():
                matches.append((rank,row))
            elif word == label.casefold():
                orphans.append((rank,row))
    if not matches and orphans:
        # Some OCR languages split the extension into a second line; don't
        # silently select an unverified variant in that case.
        raise RuntimeError(f"Found an Office filter name, but did not see .{ext} on the same choice")
    if not matches:
        raise RuntimeError(f"Could not verify a safe .{ext} choice in the Save As menu")
    # A compatible version is fine. Strongest exact name takes precedence;
    # duplicate hits at that priority indicate unexpected dropdown layout.
    rank = min(m[0] for m in matches)
    rows = [r for n,r in matches if n == rank]
    if len(rows) != 1:
        raise RuntimeError(f"Ambiguous .{ext} save filter")
    a,b,c,d = rows[0]["xyxy"]
    s.do("click", x=(a+c)//2, y=(b+d)//2, button=1)


def optional_use_requested_format(s, scenario, target):
    if target.is_file():
        return
    # LibreOffice's compatibility dialog offers Use ODF vs Use ... Format.
    frame = s.frame()
    want = scenario if scenario != "writer" else "word"
    want = {"calc":"excel","impress":"powerpoint"}.get(want,want)
    candidates = []
    for row in frame["lines"]:
        if row.get("confidence",0) < .66 or len(row.get("xyxy", ())) != 4:
            continue
        word = normalized(row["text"])
        if word.startswith("use ") and want in word.split() and "odf" not in word.split():
            a,b,c,d = row["xyxy"]
            if 550 < a < c < 1550 and 350 < b < d < 800:
                candidates.append(row)
    if len(candidates) == 1:
        a,b,c,d = candidates[0]["xyxy"]
        s.do("click", x=(a+c)//2, y=(b+d)//2, button=1)
    elif len(candidates) > 1:
        raise RuntimeError("Multiple Microsoft format confirmation buttons")


def run(s, scenario, source, target, guest_source, guest_output):
    source_state = (source.stat().st_mtime_ns, sha(source))
    s.open_file(str(guest_source / source.name))
    app = {"writer":"Writer","calc":"Calc","impress":"Impress"}[scenario]
    s.wait(app, bbox=[530,18,900,85], exact=False)
    s.dismiss_tip()
    s.key(ALT,"f")
    sleep(.4)
    try:
        _, (x,y,w,h) = s.locate("Save As", bbox=[0,95,710,465], timeout=3)
        s.do("click", x=x+w//2, y=y+h//2, button=1)
    except RuntimeError as error:
        if not str(error).startswith("Missing on-screen label:"):
            raise
        s.click("Save As", bbox=[0,256,333,195], exact=False)
    s.file_dialog("save")
    choose_export_filter(s, scenario)
    # Click the named field's first portion without requiring a GTK focus guess.
    _, (x,y,w,h) = s.locate("Name", bbox=[360,135,145,90], exact=False, timeout=4)
    s.do("click", x=x+w+75, y=y+h//2, button=1)
    s.key(CTRL,"a")
    sleep(.28)
    s.text(str(guest_output / target.name))
    sleep(.4)
    s.key(ENTER)
    sleep(.7)
    optional_use_requested_format(s, scenario, target)
    # OOXML doesn't contain content.xml; wait for a complete package.
    from time import monotonic
    from zipfile import BadZipFile
    deadline = monotonic()+16
    while True:
        if target.is_file():
            try:
                validate_package(target,scenario)
                break
            except (BadZipFile,KeyError):
                pass
        if monotonic() >= deadline:
            raise RuntimeError("Requested Office export did not finish")
        sleep(.3)
    s.key(CTRL,"w")
    s.open_file(str(guest_output / target.name))
    s.wait(app,bbox=[530,18,900,85],exact=False)
    if scenario == "writer":
        s.check(WRITER_EDIT,"reopened-docx-text")
    elif scenario == "calc":
        s.check("1640","reopened-xlsx-total",bbox=[100,190,270,190],exact=False)
    else:
        s.key(0xffc2)  # Show the two slides in order.
        s.check(SLIDE_ONE,"reopened-pptx-slide-one",exact=False)
        s.key(0xff53)
        s.check(SLIDE_TWO,"reopened-pptx-slide-two",exact=False)
        s.key(0xff1b)
    validate_package(target,scenario)
    if (source.stat().st_mtime_ns,sha(source)) != source_state:
        raise RuntimeError("Original fixture was changed")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario",choices=tuple(FORMATS))
    p.add_argument("--source-dir",required=True,type=Path)
    p.add_argument("--output-dir",required=True,type=Path)
    p.add_argument("--guest-source-dir",required=True,type=guest_dir)
    p.add_argument("--guest-output-dir",required=True,type=guest_dir)
    p.add_argument("--mcpb-dir",required=True,type=Path)
    p.add_argument("--port",type=int,required=True)
    args=p.parse_args()
    out=args.output_dir.resolve()
    (out/"recordings").mkdir(parents=True,exist_ok=True)
    source,target=files(args.scenario,args.source_dir.resolve(),out)
    with MCP(args.mcpb_dir.resolve(),out,"127.0.0.1",args.port) as mcp:
        sid=mcp.call("rpa_record_start", title=f"LibreOffice | Export {target.suffix.upper()[1:]}",
                     description="MCP-based: RPA Sandbox MCP (VNC + OCR). Explicit OOXML filter, native reopen and verification.",
                     target_app="LibreOffice",browser=False)["session_id"]
        ok=False
        try:
            run(Screen(mcp,sid),args.scenario,source,target,args.guest_source_dir,args.guest_output_dir)
            ok=True
        finally:
            info=mcp.call("rpa_record_stop",session_id=sid)
            if ok and info.get("workflow"):
                print(f"VERIFIED GUI {target.name}:",info["workflow"])
            elif ok:
                raise RuntimeError("No recording exported")
            else:
                print("GUI not verified; any partial trace is diagnostic only")


if __name__=="__main__":
    main()
