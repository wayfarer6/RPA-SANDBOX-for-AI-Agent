"""VNC-only Juice Shop helpers; use OCR from the current Firefox window."""
import os
import re
import time


def chord(vnc, modifier, key):
    vnc.key_down(modifier)
    try:
        vnc.key_press(key)
    finally:
        vnc.key_up(modifier)


def base_url(vnc, values):
    return vnc.normalize_workflow_url(vnc.resolve_credential(
        "JUICE_SHOP_URL", cred_type="url", vars=values, default=os.getenv("JUICE_SHOP_BASE_URL")))


def screen_lines(vnc):
    return vnc.ocr_read_vnc_region(host=vnc._conn_host, port=vnc._conn_port,
                                  password=vnc._conn_password or "", languages=("en",),
                                  min_confidence=0.9)


def _clean(text):
    return re.sub(r"^[^\w]+|[^\w]+$", "", text).casefold()


def label(lines, name):
    hits = [line["xyxy"] for line in lines if _clean(line["text"]) == name.casefold()]
    return hits[0] if len(hits) == 1 else None


def click(vnc, box):
    left, top, right, bottom = box
    x, y = (left + right) // 2, (top + bottom) // 2
    vnc.mouse_move(x, y)
    time.sleep(0.12)
    vnc.mouse_click(x, y)


def dismiss_browser_prompts(vnc, lines=None):
    """Decline saving the disposable password; never follow Manage Passwords."""
    lines = screen_lines(vnc) if lines is None else lines
    if any("save password" in row["text"].casefold() for row in lines):
        button = next((r["xyxy"] for r in lines if "not now" in r["text"].casefold()), None)
        if button is None:
            raise RuntimeError("Dismiss Firefox's save-password prompt before replaying this workflow")
        click(vnc, button)
        time.sleep(0.2)
    if any("connection is not secure" in row["text"].casefold() for row in lines):
        vnc.key_press(0xff1b)
        time.sleep(0.2)
    return lines


def navigate(vnc, values, route):
    """Focus an existing browser before Ctrl+L; do not assume a desktop launcher."""
    lines = screen_lines(vnc)
    dismiss_browser_prompts(vnc, lines)
    logos = [r for r in lines if _clean(r["text"]) == "owasp juice shop"
             and r["xyxy"][0] < 400 and r["xyxy"][1] < 240]
    if logos:
        # The lowest exact match is the web app logo, rather than a tab or XFCE's
        # taskbar entry. Clicking a taskbar entry can minimize the active browser.
        click(vnc, max(logos, key=lambda r: r["xyxy"][1])["xyxy"])
    else:
        titles = [r for r in lines if "Mozilla Firefox" in r["text"]]
        taskbar = [r for r in lines if r["xyxy"][1] < 40 and
                   ("Firefox" in r["text"] or "OWASP Juice Shop" in r["text"])]
        if titles:
            click(vnc, titles[0]["xyxy"])
        elif taskbar:
            # Only restore a taskbar window when no visible web app was found.
            click(vnc, taskbar[0]["xyxy"])
            time.sleep(0.4)
        elif any("File System" in r["text"] or "Activities" in r["text"] for r in lines):
            # XFCE and GNOME both provide Alt+F2. Keep the launch command static;
            # the runtime URL is entered into Firefox's address bar afterwards.
            chord(vnc, 0xffe9, 0xffbf)
            vnc.type_text("firefox --new-window")
            vnc.key_press(0xff0d)
            time.sleep(2)
        else:
            raise RuntimeError("Open Firefox in the VNC desktop first, then retry this workflow")
        lines = screen_lines(vnc)
        if not any("Mozilla Firefox" in r["text"] or _clean(r["text"]) == "owasp juice shop"
                   for r in lines):
            raise RuntimeError("Firefox did not open. Check Firefox installation and dismiss its first-run dialogs.")
    chord(vnc, 0xffe3, ord("l"))
    vnc.type_text(base_url(vnc, values) + route)
    vnc.key_press(0xff0d)
    vnc.mouse_move(1400, 700)
    time.sleep(1)


def _stable_fields(vnc, names, retries):
    """Require two stable reads so fullscreen toolbar animation cannot move the fields."""
    previous = None
    for _ in range(max(8, 2 * (1 + (3 if retries is None else retries)))):
        lines = screen_lines(vnc)
        boxes = [label(lines, name) for name in names]
        if all(boxes) and all(boxes[i][3] < boxes[i + 1][1] for i in range(len(boxes) - 1)):
            if previous and all(max(abs(a - b) for a, b in zip(old, new)) <= 3
                                for old, new in zip(previous, boxes)):
                return boxes
            previous = boxes
        else:
            previous = None
            dismiss = next((r["xyxy"] for r in lines if r["text"].endswith("Dismiss")), None)
            if dismiss and any("Welcome to OWASP Juice" in row["text"] for row in lines):
                click(vnc, dismiss)
            dismiss_browser_prompts(vnc, lines)
        time.sleep(0.4)
    raise RuntimeError("Could not locate stable " + ", ".join(names) +
                       " controls. Keep the English Firefox form visible and dismiss browser dialogs.")


def fields(vnc, retries):
    return _stable_fields(vnc, ["Email", "Password"], retries)


def open_login(vnc, values, retries):
    navigate(vnc, values, "/#/login")
    vnc.assert_ocr_text("login_heading", expected="Login", languages=("en",), retries=retries)
    fields(vnc, retries)
    vnc.assert_ocr_text("login_submit_button", expected="Log in", languages=("en",), retries=retries)


def submit_login(vnc, values, retries):
    email, _ = fields(vnc, retries)
    click(vnc, email)
    chord(vnc, 0xffe3, ord("a"))
    vnc.type_credential("JUICE_LOGIN_EMAIL", cred_type="email", vars=values)
    # Firefox's insecure-login dropdown covers the next field. Esc + Tab keeps focus
    # in the form instead of clicking the dropdown's Manage Passwords action.
    vnc.key_press(0xff1b)
    vnc.key_press(0xff09)
    chord(vnc, 0xffe3, ord("a"))
    vnc.type_credential("JUICE_LOGIN_PASSWORD", cred_type="pw", vars=values)
    vnc.key_press(0xff0d)
    vnc.assert_ocr_text("after_login_products", expected="All Products", languages=("en",),
                        retries=retries, timeout=6)


def verify_login(vnc, retries):
    dismiss_browser_prompts(vnc)
    lines = screen_lines(vnc)
    if not any("Logout" in row["text"] for row in lines):
        buttons = [row for row in lines if "Account" in row["text"]]
        if len(buttons) != 1:
            raise RuntimeError("Could not identify the Account menu")
        row = buttons[0]
        left, top, right, bottom = row["xyxy"]
        # OCR may group Account and Your Basket. Use the Account span only.
        start = row["text"].index("Account")
        width = right - left
        box_left = left + width * start // len(row["text"])
        box_right = left + width * (start + 7) // len(row["text"])
        click(vnc, (box_left, top, box_right, bottom))
    # The menu truncates long email addresses; Logout is the distinct signed-in state.
    vnc.assert_ocr_text("signed_in_logout", expected="Logout", languages=("en",), retries=retries)


def open_registration(vnc, values, retries):
    navigate(vnc, values, "/#/register")
    vnc.assert_ocr_text("registration_form", expected="User Registration", languages=("en",), retries=retries)
    return _stable_fields(vnc, ["Email", "Password", "Repeat Password", "Security Question", "Answer"], retries)


def register_user(vnc, values, retries):
    email, password, repeat, question, answer = open_registration(vnc, values, retries)
    click(vnc, question)
    vnc.key_press(0xff50)
    vnc.key_press(0xff0d)
    vnc.assert_ocr_text("security_question", expected="eldest siblings middle name", languages=("en",), retries=retries)
    # Fill email last. Cancelling Firefox autocomplete after editing an email can
    # restore the previous empty value; Tab commits it without a password-menu click.
    for box, variable, kind in ((password, "JUICE_SIGNUP_PASSWORD", "pw"),
                                (repeat, "JUICE_SIGNUP_PASSWORD", "pw"),
                                (answer, "JUICE_SIGNUP_ANSWER", "secret"),
                                (email, "JUICE_SIGNUP_EMAIL", "email")):
        vnc.key_press(0xff1b)
        click(vnc, box)
        chord(vnc, 0xffe3, ord("a"))
        vnc.type_credential(variable, cred_type=kind, vars=values)
    vnc.key_press(0xff09)
    lines = screen_lines(vnc)
    button = next((r["xyxy"] for r in lines if re.search(r"\bRegister$", r["text"])), None)
    if button is None:
        raise RuntimeError("Could not identify the Register button; no registration was submitted")
    click(vnc, button)
    time.sleep(0.4)
    dismiss_browser_prompts(vnc)
    # Success toasts expire while OCR starts. The resulting Login form is stable;
    # the end-to-end QA signs in with these same fresh credentials to verify creation.
    vnc.assert_ocr_text("registration_returns_login", expected="Login", languages=("en",),
                        retries=retries, timeout=6)
    fields(vnc, retries)
