# Nextcloud Mail demo skill

Use the [skill](SKILL.md) to register a dedicated IMAP/SMTP mailbox in Nextcloud through RPA Sandbox MCP. SMTP and IMAP are sufficient for this example.

On a dedicated local test host:

```sh
bash scripts/start_mail_lab.sh /path/to/new-private-dir
python3 scripts/check_mail_lab.py --password-file /path/to/new-private-dir/password
```

The launcher binds only to loopback. The checker submits one message to the disposable address `rpa-test@example.invalid` and verifies it in the IMAP Inbox. This local check does not establish that a separate Nextcloud server can reach the mailbox. Use an isolated, server-side private network for Nextcloud integration; do not add public ports or replace real accounts. The scripts do not configure or modify Nextcloud.

See the [GUI/OCR mail workflow scripts](gui/README.md) for the isolated Nextcloud example. The mail account and delivery fixture were verified independently; browser workflows are not marked as verified recordings.
