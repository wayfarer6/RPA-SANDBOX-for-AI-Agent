"""Send one message inside the disposable loopback lab and verify via IMAP."""
import argparse
from email.message import EmailMessage
import imaplib
from pathlib import Path
import smtplib
import time
from uuid import uuid4

ADDRESS = "rpa-test@example.invalid"
HOST = "127.0.0.1"


def check(password, smtp_port, imap_port):
    # Verify password-protected IMAP before sending anything. This also
    # waits for the lab to start without retrying message submission.
    deadline = time.monotonic() + 30
    while True:
        try:
            with imaplib.IMAP4(HOST, imap_port, timeout=4) as mailbox:
                mailbox.login("rpa-test", password)
                mailbox.select("INBOX", readonly=True)
            break
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)
    subject = "RPA synthetic self-test " + uuid4().hex
    message = EmailMessage()
    message["From"] = ADDRESS
    message["To"] = ADDRESS
    message["Subject"] = subject
    message.set_content("Synthetic local integration test only.")
    with smtplib.SMTP(HOST, smtp_port, timeout=4) as client:
        client.ehlo()
        client.login("rpa-test", password)
        if client.send_message(message, from_addr=ADDRESS, to_addrs=[ADDRESS]):
            raise RuntimeError("Synthetic address rejected")
    with imaplib.IMAP4(HOST, imap_port, timeout=4) as mailbox:
        mailbox.login("rpa-test", password)
        mailbox.select("INBOX", readonly=True)
        result, ids = mailbox.search(None, "SUBJECT", f'"{subject}"')
        if result != "OK" or len(ids[0].split()) != 1:
            raise RuntimeError("Did not find exactly one test subject over IMAP")
    print("SMTP auth/submission and IMAP Inbox: verified.")
    print("Synthetic subject:", subject)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--password-file", type=Path, required=True)
    p.add_argument("--smtp-port", type=int, default=23025)
    p.add_argument("--imap-port", type=int, default=23143)
    args = p.parse_args()
    check(args.password_file.read_text().strip(),args.smtp_port,args.imap_port)
