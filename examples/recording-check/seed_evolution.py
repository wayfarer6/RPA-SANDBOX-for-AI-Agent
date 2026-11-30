"""Initialize synthetic offline input fixture; never create credentials or connect mail transports."""
from pathlib import Path
import mailbox
import shutil
import sys

work = Path(sys.argv[1])
home = Path.home()
sources = home / ".config/evolution/sources"
sources.mkdir(parents=True, exist_ok=True)
data = home / ".local/share/evolution"
def source(uid, properties):
    (sources / f"{uid}.source").write_text(properties.strip() + "\n", encoding="utf-8")

source("rpa-demo-local", """
[Data Source]
DisplayName=RPA Demo Local
Enabled=true
Parent=local-stub

[Calendar]
BackendName=local
Color=#3465a4
Selected=true
""")
calendar = data / "calendar/rpa-demo-local"
calendar.mkdir(parents=True)
shutil.copyfile(work / "calendar-fixture.ics", calendar / "calendar.ics")

source("rpa-demo-offline", """
[Data Source]
DisplayName=RPA Demo Offline
Enabled=true

[Mail Account]
BackendName=none
IdentityUid=rpa-demo-identity
""")
source("rpa-demo-identity", """
[Data Source]
DisplayName=RPA Demo Reviewer
Enabled=true

[Mail Identity]
Address=reviewer@example.invalid
Name=RPA Demo Reviewer

[Mail Submission]
DraftsFolder=folder://local/Drafts
SentFolder=folder://local/Sent
TransportUid=rpa-demo-no-transport
""")
source("rpa-demo-no-transport", """
[Data Source]
DisplayName=Disabled demo transport
Enabled=false

[Mail Transport]
BackendName=smtp

[Authentication]
Host=127.0.0.1
Port=1
""")
root = data / "mail/local"
root.parent.mkdir(parents=True, exist_ok=True)
local = mailbox.Maildir(root)
for label in ("Drafts", "Outbox", "Sent", "Templates"):
    local.add_folder(label).close()
inbox = local.add_folder("RPA Demo Inbox")
fixture = mailbox.mbox(work / "demo-inbox.mbox")
try:
    for raw in fixture:
        msg = mailbox.MaildirMessage(raw)
        if raw["Subject"] == "RPA Demo Archived Note":
            msg.set_subdir("cur")
            msg.set_flags("S")
        else:
            msg.set_subdir("new")
            msg.set_flags("")
        inbox.add(msg)
finally:
    inbox.close()
    fixture.close()
    local.close()
