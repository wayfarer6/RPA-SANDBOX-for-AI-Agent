"""Sign into the AltoroJ lab using only the recorder's keyboard, pointer and OCR."""

import time


def sign_in(vnc, base, user, password, host, port, vnc_password, pause=0):
    target = {"host": host, "port": port, "password": vnc_password}
    vnc.connect_vnc(**target)
    try:
        # Reset the previous lab login, then open the login form in the focused browser.
        for page in ("logout.jsp", "login.jsp"):
            vnc.key_down(0xFFE3)
            try:
                vnc.key_press(ord("l"))
            finally:
                vnc.key_up(0xFFE3)
            time.sleep(0.5)
            vnc.type_text(base + page, delay=0.04)
            vnc.key_press(0xFF0D)
            time.sleep(1)
        for _ in range(5):
            lines = vnc.ocr_read_vnc_region(**target, languages=("en",))
            boxes = {
                label: [r["xyxy"] for r in lines if r["text"].strip() == label]
                for label in ("Username:", "Password:", "Online Banking Login")
            }
            if all(len(matches) == 1 for matches in boxes.values()):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("Login form labels missing or ambiguous")
        user_box, pass_box, heading = (matches[0] for matches in boxes.values())

        def middle(box):
            return round((box[1] + box[3]) / 2)

        spacing = middle(pass_box) - middle(user_box)
        if not (
            heading[3] < user_box[1]
            and 15 <= spacing <= 50
            and abs(user_box[0] - pass_box[0]) < 12
        ):
            raise RuntimeError("Unexpected login form layout")
        # Inputs share a left edge. The button sits one row below the password.
        x = round(max(user_box[2], pass_box[2]) + spacing * 1.5)
        for y, value in (
            (middle(user_box), user),
            (middle(pass_box), password),
            (middle(pass_box) + spacing, None),
        ):
            vnc.mouse_move(x, y)
            time.sleep(max(0.25, pause))
            vnc.mouse_click(x, y)
            if value is not None:
                vnc.type_text(value, delay=0.06)
                time.sleep(pause)
        time.sleep(0.7)
        vnc.assert_ocr_text(
            "signed_in",
            expected="Hello RPA Demo",
            languages=("en",),
            timeout=12,
            **target,
        )
    finally:
        vnc.disconnect_vnc()
