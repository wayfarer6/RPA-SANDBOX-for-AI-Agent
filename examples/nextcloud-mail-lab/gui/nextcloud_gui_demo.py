"""Nextcloud VNC-only workflows. Authenticated disposable profile required."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import sys
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import uuid4

APP_MARKERS = {
    "files": ("all files", "new file", "no files", "upload files"),
    "calendar": ("new event", "today", "new calendar", "week"),
    "mail": ("add account", "connect your mail account", "new message", "new mail", "inbox", "email address"),
}
APP_NAMES = {"files": "Files", "calendar": "Calendar", "mail": "Mail"}


def normal(s):
    return " ".join(re.findall(r"[\w]+",s.casefold()))


def validate_root(value):
    u=urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError("Use the trusted HTTPS Nextcloud installation root")
    if any(c in value for c in "\r\n") or any(s in {".",".."} for s in u.path.split("/")):
        raise ValueError("Invalid Nextcloud installation root")
    return value.rstrip("/")


def default_rows(frame):
    for item in frame["lines"]:
        bounds=item.get("xyxy") or []
        if len(bounds)==4 and item.get("confidence",0)>=.64:
            x1,y1,x2,y2=bounds
            if 0<=x1<x2<=1920 and 0<=y1<y2<=1080:
                yield normal(item["text"]),bounds


class VNC:
    def __init__(self, screen, root):
        self.s,self.root=screen,root

    def check_auth(self, frame):
        u=urlsplit(self.root)
        chrome=[label for label,(_,y,_,_) in default_rows(frame) if 95<=y<=138]
        host=normal(u.netloc)
        if not any(line==host or line.startswith((host+" ","https "+host+" ")) for line in chrome):
            return False
        forbidden=("log in to nextcloud","access denied","captcha","warning potential security risk ahead",
                   "secure connection failed","incorrect password","two factor authentication")
        if any(any(x in label for x in forbidden) for label,(_,y,_,_) in default_rows(frame) if y>=142):
            raise RuntimeError("Unexpected login, access or certificate challenge. Stopped.")
        return True

    def find(self, labels, area=(0,140,1920,1080), *, starts=False, timeout=18):
        expect={normal(label) for label in labels}
        x1,y1,x2,y2=area
        deadline=monotonic()+timeout
        while True:
            f=self.s.frame()
            if self.check_auth(f):
                rows=[]
                for label,(a,b,c,d) in default_rows(f):
                    if x1<=(a+c)/2<=x2 and y1<=(b+d)/2<=y2:
                        if label in expect or starts and any(label.startswith(term+" ") for term in expect):
                            rows.append((label,(a,b,c,d)))
                if len(rows)==1:
                    return f,rows[0]
                if len(rows)>1:
                    raise RuntimeError(f"Ambiguous OCR match for {sorted(expect)}; no click was sent")
            if monotonic()>=deadline:
                raise RuntimeError(f"No verified on-screen control: {sorted(expect)}")
            sleep(.35)

    def click(self, labels, area=(0,140,1920,1080), **opts):
        _,(_,(a,b,c,d))=self.find(labels,area,**opts)
        self.s.do("click",x=(a+c)//2,y=(b+d)//2,button=1)

    def has(self, labels):
        f=self.s.frame()
        return self.check_auth(f) and any(label in {normal(v) for v in labels}
                                              for label,(_,y,_,_) in default_rows(f) if y>=140)

    def open(self, app):
        from office_demo import CTRL, ENTER
        if self.has(APP_MARKERS[app]):
            return
        self.goto(app)
        deadline=monotonic()+50
        while monotonic()<deadline:
            if self.has(APP_MARKERS[app]):
                return
            sleep(.5)
        raise RuntimeError(f"The {app} interface was not verified")

    def goto(self, app):
        from office_demo import CTRL, ENTER
        # Firefox can still be transferring focus after Ctrl+L. Separate the
        # prefix from the rest and never submit if the complete address was
        # not read from the URL bar. A malformed address must not become search.
        self.s.key(CTRL,"l")
        sleep(1.0)
        self.s.key(CTRL,"a")
        sleep(.4)
        destination=f"{self.root}/apps/{app}/"
        for chunk in ("https://", destination.removeprefix("https://")):
            self.s.text(chunk)
            sleep(.55)
        address=self.s.frame([235,85,1320,56])
        words=" ".join(normal(item["text"]) for item in address["lines"])
        if not words.startswith(normal(destination)):
            raise RuntimeError("Complete HTTPS URL was not verified in the address bar; not submitting")
        self.s.key(ENTER)

    def mark(self, labels, name, area=(0,140,1920,1080), **opts):
        f,(text,(a,b,c,d))=self.find(labels,area,**opts)
        x,y=max(a-7,0),max(b-7,0)
        self.s.mcp.call("rpa_record_save_region",session_id=self.s.session,kind="ocr",frame_id=f["frame_id"],
                        bbox=[x,y,min(c+7,1920)-x,min(d+7,1080)-y],
                        name=name,expected_text=text,languages=["en"])

    def add_control(self, word):
        try:
            self.click(("New","New file","t New","o New","4 New"),(330,178,445,235),timeout=3)
        except RuntimeError as exc:
            if not str(exc).startswith("No verified on-screen control:"):
                raise
            # In this documented 1920x1080 Files layout the compact + New
            # button is just left of the All files breadcrumb. Its tiny
            # text may be missed; open this menu only on the recognized row.
            _, (_,(a,b,c,d)) = self.find(("All files",),(449,185,900,230),starts=True)
            x=(a+c)//2-105
            if not 345 <= x <= 433:
                raise RuntimeError("The Files toolbar layout changed")
            self.s.do("click",x=x,y=(b+d)//2,button=1)
        self.click((word,),(330,213,1120,805))


def file_upload(v, fixture):
    """Upload a unique file to a unique test folder, never overwrite."""
    from office_demo import CTRL,ENTER
    if not re.fullmatch(r"/[A-Za-z0-9_./-]+",fixture) or ".." in Path(fixture).parts:
        raise ValueError("A disposable absolute guest fixture path is required")
    name=Path(fixture).name
    if not re.fullmatch(r"rpa-demo-[0-9a-f]{8,16}\.txt",name):
        raise ValueError("Upload only a unique synthetic rpa-demo-*.txt file")
    folder="RPA Demo "+name.removeprefix("rpa-demo-").removesuffix(".txt")
    v.open("files")
    v.add_control("New folder")
    v.find(("New folder",),(260,200,1670,830))
    v.s.key(CTRL,"a")
    v.s.text(folder)
    try:
        v.click(("Create","Create folder"),(430,252,1540,920),timeout=3)
    except RuntimeError as exc:
        # Ambiguity means stop. A verification timeout alone permits Return
        # on the focused name input documented for this fixture flow.
        if not str(exc).startswith("No verified on-screen control:"):
            raise
        v.s.key(ENTER)
    v.click((folder,),(220,250,1730,890))
    v.mark((folder,),"synthetic-test-folder",(240,140,1650,370),starts=True)
    v.add_control("Upload files")
    v.s.file_dialog("open")
    v.s.key(CTRL,"l")
    v.s.text(fixture)
    v.s.key(ENTER)
    v.mark((name,),"synthetic-upload-visible",(220,240,1680,1020))


def verified_file(v, basename):
    if not re.fullmatch(r"rpa-demo-[0-9a-f]{8,16}\.txt",basename):
        raise ValueError("Only the synthetic file can be opened or removed")
    folder="RPA Demo "+basename.removeprefix("rpa-demo-").removesuffix(".txt")
    # Never reopen another folder by a name from untrusted page content.
    v.find((folder,),(280,170,1680,390),starts=True)
    return v.find((basename,),(360,240,1580,1015))


def file_action(v, basename, action):
    _,(_,(a,b,c,d))=verified_file(v,basename)
    # The Files row action ellipsis is at x≈1640 in the calibrated
    # 1920px wide list. Anchor its row to the recognized exact file name.
    if not 240 <= (b+d)//2 <= 1015:
        raise RuntimeError("Unexpected Files row location")
    v.s.do("click",x=1640,y=(b+d)//2,button=1)
    v.click((action,),(1110,245,1900,1030))


def downloaded_matches(path, expected_hash, timeout=20):
    if not re.fullmatch(r"[a-f0-9]{64}",expected_hash):
        raise ValueError("Independent fixture SHA-256 is required")
    deadline=monotonic()+timeout
    while monotonic()<deadline:
        if path.is_symlink():
            raise RuntimeError("Unexpected symbolic link in the test download folder")
        if path.is_file() and path.stat().st_size <= 2048:
            if sha256(path.read_bytes()).hexdigest()==expected_hash:
                return
        sleep(.35)
    raise RuntimeError("The download could not be independently verified by checksum")


def file_download(v, basename, download_dir, expected_hash):
    # Browser settings must already target the disposable guest/host shared
    # folder. Existing downloads must never be counted or overwritten.
    target=download_dir/basename
    if not download_dir.is_dir() or target.exists():
        raise RuntimeError("Use an existing clean test download folder")
    file_action(v,basename,"Download")
    downloaded_matches(target,expected_hash)


def file_remove(v, basename, download_dir, expected_hash):
    target=download_dir/basename
    downloaded_matches(target,expected_hash,timeout=2)
    # Match only normal trash/delete, never a permanent deletion action.
    file_action(v,basename,"Delete file")
    deadline=monotonic()+18
    while monotonic()<deadline:
        frame=v.s.frame()
        if v.check_auth(frame):
            labels={label for label,_ in default_rows(frame)}
            if normal(basename) not in labels:
                folder="RPA Demo "+basename.removeprefix("rpa-demo-").removesuffix(".txt")
                if any(label.startswith(normal(folder)) for label in labels):
                    v.mark((folder,),"test-folder-remains",(280,170,1680,390),starts=True)
                    return
        sleep(.4)
    raise RuntimeError("File disappearance was not verified. Do not repeat blindly.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("open-files","open-calendar","open-mail","file-upload","file-download","file-remove"))
    p.add_argument("--root",required=True)
    p.add_argument("--mcpb-dir",type=Path,required=True)
    p.add_argument("--office-driver-dir",type=Path,required=True)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--port",type=int,required=True)
    p.add_argument("--fixture",help="Only needed for file-upload. Absolute path inside VNC guest.")
    p.add_argument("--file",help="Exact synthetic file name from the upload")
    p.add_argument("--download-dir",type=Path)
    p.add_argument("--fixture-sha256")
    args=p.parse_args()
    root=validate_root(args.root)
    sys.path.insert(0,str(args.office_driver_dir.resolve()))
    from office_demo import MCP,Screen
    work=args.work.resolve()
    (work/"recordings").mkdir(parents=True,exist_ok=True)
    app=args.action.removeprefix("open-") if args.action.startswith("open-") else "files"
    if args.action=="file-upload" and not args.fixture:
        p.error("file-upload requires a synthetic fixture path")
    if args.action in ("file-download","file-remove"):
        if not (args.file and args.download_dir and args.fixture_sha256):
            p.error("give --file, --download-dir and --fixture-sha256")
        if not re.fullmatch(r"rpa-demo-[0-9a-f]{8,16}\.txt",args.file):
            p.error("file must be the exact synthetic rpa-demo-*.txt name")
    with MCP(args.mcpb_dir.resolve(),work,"127.0.0.1",args.port) as mcp:
        c=[item for item in mcp.call("rpa_list_collections")["collections"] if item["title"]=="Nextcloud"]
        if len(c)>1:
            raise RuntimeError("Multiple collections named Nextcloud; select an isolated workspace")
        if not c:
            c=[mcp.call("rpa_create_collection",title="Nextcloud",target_app="Nextcloud",
                 description="MCP-based: RPA Sandbox MCP (VNC + local OCR). Synthetic Nextcloud demos.")["collection"]]
        session=mcp.call("rpa_record_start",title=f"Nextcloud | {args.action}",target_app="Nextcloud",
                         description=f"MCP-based: RPA Sandbox MCP (VNC + local OCR). {args.action}.",
                         browser=False)["session_id"]
        v=VNC(Screen(mcp,session),root)
        verified=False
        try:
            if args.action=="file-upload":
                file_upload(v,args.fixture)
            elif args.action=="file-download":
                file_download(v,args.file,args.download_dir,args.fixture_sha256)
            elif args.action=="file-remove":
                file_remove(v,args.file,args.download_dir,args.fixture_sha256)
            else:
                v.open(app)
                # Select a stable ready label individually to prevent ambiguity.
                for marker in APP_MARKERS[app]:
                    try:
                        v.mark((marker,),"visible-app",timeout=1)
                    except RuntimeError as error:
                        if not str(error).startswith(("No verified on-screen control:","Ambiguous OCR match")):
                            raise
                    else:
                        break
                else:
                    raise RuntimeError("No unique on-screen ready label for export")
            verified=True
        finally:
            record=mcp.call("rpa_record_stop",session_id=session)
            if verified and record.get("workflow") and record.get("events"):
                mcp.call("rpa_collection_member",collection_id=c[0]["id"],workflow=record["workflow"],action="add")
                print("Verified and saved to Nextcloud:",record["workflow"])
            elif verified:
                raise RuntimeError("GUI step completed, but no successful native export was returned")


if __name__=="__main__":
    main()
