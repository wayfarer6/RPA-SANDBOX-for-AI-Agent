# Nextcloud Mail · RPA Sandbox MCP (VNC + local OCR)

This demo separates the browser workflow from the fixture checker. The browser does not use Nextcloud APIs or Selenium. The separate checker seeds synthetic messages and checks delivery via IMAP. No POP3.

## Isolated setup

Run the disposable Nextcloud and GreenMail pair on the test host. Publish Nextcloud only on its loopback port `18087` and use an SSH local forward to that port. The only permitted HTTP origin in the Podman desktop is `http://host.containers.internal:18087`, via this tunnel. Do not open the port publicly. Enable private SMTP/IMAP addresses **only in the disposable Nextcloud instance**, not in the operating server. Leave TLS policy alone for real mail providers.

Open the disposable account in Firefox. Set zoom so the complete Mail setup is visible. In Mail → Manual, register display name `RPA Mail Demo`, address `rpa-test@example.invalid`, IMAP host `demo-mailserver` port `3143`, SMTP host `demo-mailserver` port `3025`, account name `rpa-test` for both. Plain transport is for this internal fixture only. Read the password from the private runtime configuration off camera. Record only after setup and do not record input of any password.

## Workflows

Use a new `RPA DEMO` + eight lowercase hexadecimal digits per test. Seed with the fixture checker for read, search, reply, forward, star, or trash; do not seed the same subject as the compose test. Check visual inbox, search results, matching draft, or matching trash message as appropriate. Send/reply/forward can only target the fixture address and require an explicit flag. If Mail shows a different layout, or a control or receipt is ambiguous, stop and inspect. Never retry a send because the receipt check timed out.

```sh
export RPA_QA_ROOT=/path/to/rpa-qa
export RPA_WORKSPACE=/path/to/isolated/workflow-state
./run-mail-gui.sh open --subject 'RPA DEMO 18dfe32a'
./run-mail-gui.sh read --subject 'RPA DEMO 18dfe32a'
./run-mail-gui.sh search --subject 'RPA DEMO 18dfe32a'
./run-mail-gui.sh draft --subject 'RPA DEMO 28dfe32a'
./run-mail-gui.sh reply --subject 'RPA DEMO 18dfe32a' --allow-synthetic-send
./run-mail-gui.sh forward --subject 'RPA DEMO 18dfe32a' --allow-synthetic-send
./run-mail-gui.sh compose --subject 'RPA DEMO 38dfe32a' --allow-synthetic-send
./run-mail-gui.sh unread --subject 'RPA DEMO 18dfe32a'
./run-mail-gui.sh archive --subject 'RPA DEMO 18dfe32a'
./run-mail-gui.sh star --subject 'RPA DEMO 18dfe32a'
./run-mail-gui.sh trash --subject 'RPA DEMO 18dfe32a' --allow-synthetic-trash
```

For compose, reply and forward, check actual inbox delivery with `mail_fixture.py check-compose|check-reply|check-forward --subject ...`. Reply verification also checks the referenced seed message. A click or sent toast by itself is not evidence of delivery.

Afterward, stop the isolated Nextcloud and demo mail containers, close the tunnel, and leave the private folder and environment files in place.

## Verification status
Tested: isolated web endpoint via SSH; Nextcloud Mail IMAP account creation via OCC and successful IMAP login; Inbox synchronization (1 synthetic message); synthetic SMTP seeding and IMAP receipt; 10 safety and selection unit tests.
Not yet tested end to end: the browser key/click stages and their native recordings. They fail closed when a label, layout or exact fixture cannot be verified. This package contains source scripts, not claimed replayable recordings.
