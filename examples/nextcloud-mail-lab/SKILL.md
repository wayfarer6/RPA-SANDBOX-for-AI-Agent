---
name: nextcloud-mail-lab
description: Register a disposable IMAP plus SMTP mailbox in Nextcloud Mail through the RPA Sandbox GUI, and verify one synthetic self-addressed message.
---

# Nextcloud Mail registration lab

## Route the protocol

- Use Nextcloud Mail’s **Connect your mail account → Manual** for **IMAP (inbound) and SMTP (outbound)**.
- The SMTP/IMAP connections originate from the **Nextcloud server**, not from the RPA browser. A mail container published only to the RPA Mac’s loopback cannot be reached from a separate Nextcloud server. Use a disposable instance on the same private network as Nextcloud, or a separately authorized private mail endpoint. Do not publish the toy server to the internet, circumvent Nextcloud outbound-network restrictions, or bypass TLS validation.
- [Nextcloud Mail user guide](https://docs.nextcloud.com/server/stable/user_manual/en/groupware/mail.html) · [Nextcloud Mail project](https://github.com/nextcloud/mail) · [GreenMail lab reference](https://greenmail-mail-test.github.io/greenmail/)

## Record the manual setup

Use RPA Sandbox MCP over VNC with local OCR. Start from the authenticated, dedicated test account. Open Mail, verify the setup heading, select **Manual**, and identify the visible inbound and outbound sections before entering anything. Read the actual field labels on this deployment rather than assuming coordinates.

1. Choose a **disposable** display name and synthetic address. Keep hostname, port and encryption parameters distinct for inbound IMAP and outbound SMTP. Verify from the authorized server network that the mail endpoint and its certificate are suitable before saving. Do not reuse the Nextcloud login password as the mailbox password.
2. Enter mailbox authentication via protected runtime variables with `rpa_record_credential`; plain RPA text actions, screenshots of credential entry, agent notes and repository examples must not contain secrets. Keep the transport settings consistent with the private service and its security policy.
3. Confirm the intended test account and both connection settings once, then click **Connect**. Verify the intended account and Inbox are visible before counting registration as successful. On connection error, leave settings intact and report the failing step; do not submit blindly again.
4. If test sending is in scope, create a unique synthetic subject and send exactly one message to the same disposable address, with no other targets. Confirm it appears in the intended account’s Inbox. Stop on recipient ambiguity. Include only genuinely verified recordings in the private `Nextcloud` collection.

## Run a loopback protocol check

The bundled `scripts/check_mail_lab.py` sends and receives only through `127.0.0.1`, addressed to `rpa-test@example.invalid`. It verifies SMTP authentication/submission and IMAP read-only Inbox search. Default local ports: SMTP 23025, IMAP 23143. Run with `python3 scripts/check_mail_lab.py --password-file /private/path/to/test-password`. This probe proves the lab protocols, **not** Nextcloud GUI registration or production mail deliverability.
