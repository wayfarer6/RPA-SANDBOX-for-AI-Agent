"""Seed/check synthetic IMAP mail. Run on the isolated lab only; never a GUI substitute."""
import argparse
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
import imaplib
import ipaddress
import os
import re
import smtplib
import time
from uuid import uuid4

ADDRESS = "rpa-test@example.invalid"
BODY = "RPA sandbox fixture. No real correspondence."
HOSTS = {"demo-mailserver", "127.0.0.1"}
SEED = re.compile(r"RPA DEMO [0-9a-f]{8}", re.ASCII)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("seed","check-compose","check-reply","check-forward"))
    p.add_argument("--host", choices=sorted(HOSTS), default="demo-mailserver")
    p.add_argument("--fixture-ip", help="Private IPv4 for the inspected internal Docker mail container")
    p.add_argument("--subject", required=True)
    x = p.parse_args()
    target = x.host
    if x.fixture_ip:
        address = ipaddress.IPv4Address(x.fixture_ip)
        if not any(address in ipaddress.IPv4Network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            p.error("Fixture IP must be on a private IPv4 network")
        target = str(address)
    if not SEED.fullmatch(x.subject):
        p.error("Use a unique synthetic subject of form RPA DEMO a1b2c3d4")
    password = os.environ.get("RPA_MAIL_PASSWORD")
    if not password:
        p.error("Provide RPA_MAIL_PASSWORD privately at runtime")
    expected = {"check-compose": x.subject, "check-reply": "Re: "+x.subject,
                "check-forward": "Fwd: "+x.subject}.get(x.action, x.subject)
    if x.action == "seed":
        msg = EmailMessage()
        msg["From"] = ADDRESS
        msg["To"] = ADDRESS
        msg["Subject"] = x.subject
        msg["Message-ID"] = f"<rpa-{uuid4().hex}@example.invalid>"
        msg.set_content("Synthetic inbound fixture for Nextcloud Mail.")
        with smtplib.SMTP(target,3025,timeout=5) as client:
            client.login("rpa-test", password)
            client.send_message(msg)
    for _ in range(11):
        with imaplib.IMAP4(target,3143,timeout=6) as client:
            client.login("rpa-test",password)
            client.select("INBOX",readonly=True)
            status, data = client.uid("SEARCH",None,"SUBJECT",f'"{expected}"')
            assert status == "OK"
            for uid in reversed(data[0].split()):
                status, found = client.uid("FETCH",uid,"(BODY.PEEK[])")
                if status != "OK":
                    continue
                raw = next((part[1] for part in found if isinstance(part,tuple)),None)
                if not raw:
                    continue
                msg = BytesParser(policy=policy.default).parsebytes(raw)
                if str(msg["Subject"]).casefold() != expected.casefold() or str(msg["To"]).casefold() != ADDRESS:
                    continue
                if x.action == "check-reply" and not re.fullmatch(r"<rpa-[0-9a-f]{32}@example\.invalid>", str(msg["In-Reply-To"])):
                    continue
                body = msg.get_body(preferencelist=("plain","html"))
                if x.action != "seed" and (not body or BODY not in body.get_content()):
                    continue
                print("IMAP verified exact synthetic subject, recipient and applicable reply headers/body")
                return
        time.sleep(2)
    raise SystemExit("No matching delivery. Do not automatically retry a GUI send.")

if __name__ == "__main__":
    main()
