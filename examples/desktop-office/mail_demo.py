"""Fixture-only Evolution mail triage and reply-draft stage. No mail transport."""
from datetime import datetime, time, timedelta
from json import dumps

INBOX = "RPA Demo Inbox"
REQUEST = "RPA Demo Schedule Request"
DIGEST = "RPA Demo Weekly Digest"
ARCHIVED = "RPA Demo Archived Note"
SENDER = "organizer@example.invalid"
IDENTITY = "reviewer@example.invalid"
PROPOSED = "December 3 at 10:15 to 10:45 KST"


def reply_plan(events, start, end):
    """Find an alternative in 30-minute increments, respecting opaque events."""
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise ValueError("A positive, time-zone-aware request is required")
    busy = []
    for event in events:
        if str(event.get("TRANSP", "OPAQUE")).upper() == "TRANSPARENT":
            continue
        if any(k in event for k in ("RRULE", "RDATE", "RECURRENCE-ID", "EXDATE")):
            raise ValueError("Recurring events are outside this sample")
        begin = event.decoded("DTSTART")
        finish = event.decoded("DTEND") if "DTEND" in event else None
        if not isinstance(begin, datetime):
            if isinstance(finish, datetime):
                raise ValueError("Mismatched all-day event")
            finish = finish or begin + timedelta(days=1)
            begin = datetime.combine(begin, time.min, start.tzinfo)
            finish = datetime.combine(finish, time.min, start.tzinfo)
        else:
            finish = finish or begin + (event.decoded("DURATION") if "DURATION" in event else timedelta())
            if not isinstance(finish, datetime) or begin.tzinfo is None or finish.tzinfo is None:
                raise ValueError("Floating or mismatched event time")
        busy.append((begin, finish, str(event.get("SUMMARY", ""))))
    overlapping = lambda a, b: [name for x, y, name in busy if a < y and x < b]
    conflicts = overlapping(start, end)
    if not conflicts:
        return [], start
    close = datetime.combine(start.date(), time(17), start.tzinfo)
    duration = end - start
    # The fixture asks for the next half-hour grid slot, not merely a shifted time.
    candidate = (start + timedelta(minutes=30))
    candidate = candidate.replace(minute=candidate.minute // 30 * 30, second=0, microsecond=0)
    while candidate + duration <= close:
        if not overlapping(candidate, candidate + duration):
            return conflicts, candidate
        candidate += timedelta(minutes=30)
    return conflicts, None


def run(screen, work, guest, stamp):
    # Imported lazily to avoid an import cycle; uses the same calibrated view and recorder.
    from office_demo import CTRL, HOME, ENTER, H, W, SEOUL, calendar_items, export_calendar, normalized
    sidebar = [0,95,450,H-145]
    rows = [290,175,W-350,430]
    toolbar = [0,0,W,175]
    editor = [0,130,W,H-160]
    screen.key(CTRL, "1")
    # Check Drafts first so rerunning cannot silently create another draft.
    screen.click("Drafts", bbox=sidebar, exact=False)
    screen.wait("Drafts", bbox=toolbar, exact=False)
    existing = screen.frame(rows)
    if any(normalized(REQUEST) in normalized(line["text"]) for line in existing["lines"]):
        raise RuntimeError("A matching draft already exists; inspect it instead of duplicating it")
    screen.click(INBOX, bbox=sidebar, exact=False)
    screen.check(INBOX, "mail-local-inbox", bbox=sidebar, exact=False)
    screen.click("All Messages", bbox=toolbar, exact=False)
    screen.click("Unread Messages", exact=False)
    inbox = screen.frame(rows)
    observed = {normalized(line["text"]) for line in inbox["lines"] if line["confidence"] >= .70}
    unread = [label for label in (REQUEST, DIGEST) if any(normalized(label) in line for line in observed)]
    if len(unread) != 2 or any(normalized(ARCHIVED) in line for line in observed):
        raise RuntimeError("Unread view differs from the expected two synthetic messages")
    print("Verified fixture unread:", dumps(unread))
    screen.click(REQUEST, bbox=rows, exact=False)
    screen.check(PROPOSED, "mail-request-visible", bbox=[290,395,W-350,H-395], exact=False)

    export = export_calendar(screen, work, guest, f"mail-calendar-{stamp}.ics")
    events = calendar_items(export)
    if "office-demo-timed@example.invalid" not in {str(e.get("UID")) for e in events}:
        raise RuntimeError("Missing approved synthetic calendar fixture")
    begin = datetime(2026, 12, 3, 10, 15, tzinfo=SEOUL)
    end = begin + timedelta(minutes=30)
    conflicts, suggested = reply_plan(events, begin, end)
    if suggested is None:
        reply = "The proposed time conflicts with another appointment. Could you suggest another time?"
    elif conflicts:
        end_suggestion = suggested + (end - begin)
        reply = f"The proposed time is busy. Could we meet at {suggested:%H:%M} to {end_suggestion:%H:%M} KST instead?"
    else:
        reply = "The proposed 10:15 to 10:45 KST slot is free for the demo."
    print("Calendar check:", dumps({"conflicts":conflicts,"suggested":suggested.isoformat() if suggested else None}))

    screen.key(CTRL, "1")
    screen.click(INBOX, bbox=sidebar, exact=False)
    # Opening the message may mark it read. Restore the full view before finding it again.
    screen.click("Unread Messages", bbox=toolbar, exact=False)
    screen.click("All Messages", exact=False)
    screen.click(REQUEST, bbox=rows, exact=False)
    screen.key(CTRL, "r")
    # Stop before any typing if the dummy From/To or subject does not match.
    for label in (REQUEST, IDENTITY, SENDER):
        screen.wait(label, bbox=[0,0,W,370], exact=False)
    # Evolution focuses the reply body when opening Reply to Sender (reply-above style).
    screen.key(CTRL, HOME)
    screen.text(reply)
    screen.key(ENTER)
    screen.check(reply, "mail-composer-draft-text", bbox=editor, exact=False)
    screen.click("File", bbox=[0,0,400,155])
    screen.click("Save Draft", bbox=[0,35,700,730])
    screen.key(CTRL, "w")

    screen.click("Outbox", bbox=sidebar, exact=False)
    screen.wait("Outbox", bbox=toolbar, exact=False)
    outbox = screen.frame(rows)
    if any(normalized(REQUEST) in normalized(line["text"]) for line in outbox["lines"]):
        raise RuntimeError("The demo message unexpectedly appears in Outbox; keep the profile offline")
    screen.click("Drafts", bbox=sidebar, exact=False)
    screen.check(REQUEST, "mail-draft-listed", bbox=rows, exact=False)
    screen.click(REQUEST, bbox=rows, exact=False)
    screen.key(ENTER)
    screen.check(reply, "mail-draft-reopened", bbox=editor, exact=False)
    for label in (IDENTITY, SENDER):
        screen.wait(label, bbox=[0,0,W,370], exact=False)
    print("Verified local reply draft; no send action was used.")
