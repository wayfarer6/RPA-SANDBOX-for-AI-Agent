---
name: office-desktop
description: Run and verify RPA Sandbox Writer document creation and editing, a bounded Excel VBA to LibreOffice Python/UNO migration, and Evolution ICS calendar demos in an isolated XFCE desktop. Use when native app UI or a persistent calendar workflow is outside the configured document tools.
---

# Office desktop demo

Read the bundled `rpa-sandbox` skill first. Inspect the available workflows and pipelines. If an office recording is missing, use the authoring driver documented in the demo README; never claim a generated or partial recording passed replay.

## Document authoring

- Use the dedicated guest, 1920×1080 at 100% scaling and a maximized target application. Before each shortcut, confirm the intended app and dialog are focused. Use Ctrl+N/O/S or Ctrl+Shift+S for the predictable actions. When a workflow needs a menu or confirmation, use a fresh OCR frame to locate a unique label, then click within that control. Stop if a label is ambiguous, the display changed, or an unexpected warning appears.
- Use ODT/ODS and a new copy, then reopen the saved file and inspect it. Do not verify clipboard content or a success banner alone. Run against synthetic fixtures, not personal documents.

## Convert Excel VBA to LibreOffice Python

1. Read the VBA as text. List source sheets, input/output range, formats, and side effects. Known subset for this example: one worksheet, explicit A1 ranges, numeric SUM, grouped number format and bold. Excel's Workbook/Range objects are not the LibreOffice UNO API.
2. Translate the behavior to Python/UNO using the equivalent operations on the current Calc document. Preserve input semantics; do not silently replace a formula with a snapshot or a string with a number. Give the translated script and a report listing any unsupported behavior. For COM/ActiveX, external operations, event handlers, or ambiguous conversions, stop for review.
3. Review the script before adding it to a disposable LibreOffice user profile. Do not lower macro security or run user-provided VBA. In Calc use the normal macro dialog to select the reviewed Python entry point and run it.
4. Check the result against fixture values independently, save a copy, reopen it, and check both stored value and formatting. For the bundled example B5 must be numeric 1615 with grouping and bold.

## Calendar

Use only the local test calendar, never a personal/synced calendar. Export through Evolution; parse the ICS with an iCalendar library rather than OCR-ing dates off a monthly grid. Distinguish all-day dates from time-zone-aware times. Use a generated ICS with a stable UID for an explicitly requested appointment, import it into the test calendar, export again, and verify one matching event (title, time and no attendees). Check the prior export before retrying; never replay a write trace blindly.

## Mail triage and draft

Use the offline Evolution demo profile with its dummy identity and imported MBOX only. Check unread subjects in the UI, verify the synthetic request in its preview, and use the exported local ICS to check overlap. Reply to the sender with Ctrl+R, verify the dummy From/To fields, and use the visible Save Draft command. Reopen locally and verify the draft. Do not use Send, Send Later, or a real SMTP identity; a stopped run does not authorize a retry that would duplicate the draft.
