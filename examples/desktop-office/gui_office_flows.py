"""GUI-only new ODS and ODP examples. All interactive input goes through VNC."""
from time import sleep
from office_formats import CALC_ROWS, SLIDE_ONE, SLIDE_TWO, verify_calc_table, verify_impress

LEFT, RIGHT, DOWN = 0xff51, 0xff53, 0xff54
TITLEBAR = [530, 18, 900, 85]
SLIDE = [300, 130, 1320, 760]


def calc_cell(s, row, col, text):
    from office_demo import CTRL, HOME, ENTER
    s.key(CTRL, HOME)
    for _ in range(row):
        s.key(DOWN)
    if col == 1:
        s.key(RIGHT)
    sleep(.28)  # Wait for Calc to move focus before sending the first character.
    s.text(str(text))
    sleep(.12)
    s.key(ENTER)
    sleep(.16)


def calc_sheet(s, work, guest):
    from office_demo import CTRL, output_ready, sha
    original = work / "calc-sheet-original.ods"
    edited = work / "calc-sheet-edited.ods"
    if original.exists() or edited.exists():
        raise RuntimeError("Use a clean demo folder; neither Calc output may exist")
    s.wait("Calc", bbox=TITLEBAR, exact=False)
    s.key(CTRL, "n")
    s.wait("Calc", bbox=TITLEBAR, exact=False)
    s.dismiss_tip()
    sleep(.65)
    for y, (left, right) in enumerate(CALC_ROWS):
        calc_cell(s, y, 0, left)
        calc_cell(s, y, 1, "=SUM(B2:B4)" if y == 4 else right)
    s.check("Amount", "calc-sheet-heading", bbox=[98,185,190,85], exact=False)
    s.check("1615", "calc-sheet-initial-sum", bbox=[0,75,700,540], exact=False)
    s.save_file(f"{guest}/{original.name}")
    output_ready(original)
    verify_calc_table(original, edited=False)
    checksum = sha(original)
    calc_cell(s, 3, 1, 100)
    s.check("1640", "calc-sheet-edited-sum", bbox=[0,75,700,540], exact=False)
    s.save_file(f"{guest}/{edited.name}", copy=True)
    output_ready(edited)
    verify_calc_table(edited)
    s.key(CTRL, "w")
    s.open_file(f"{guest}/{edited.name}")
    s.check("1640", "calc-sheet-reopened", bbox=[0,75,700,540], exact=False)
    if sha(original) != checksum:
        raise RuntimeError("Original Calc example was unexpectedly modified")


def impress_slides(s, work, guest):
    from office_demo import CTRL, ESC, output_ready
    result = work / "impress-slides.odp"
    if result.exists():
        raise RuntimeError("Use a clean demo folder; the Impress output may not exist")
    s.wait("Impress", bbox=TITLEBAR, exact=False)
    s.key(CTRL, "n")
    s.wait("Impress", bbox=TITLEBAR, exact=False)
    # Quit only the observed initial template chooser; no template is selected.
    try:
        s.wait("Select a Template", bbox=[550,220,820,120], exact=False, timeout=2)
    except RuntimeError as error:
        if not str(error).startswith("Missing on-screen label:"):
            raise
    else:
        s.click("Close", bbox=[1050,740,320,200])
        sleep(.5)
    # Start with a new untouched document in the Title Slide layout with the
    # optional template picker already dismissed. Require the title placeholder.
    s.click("Click to add Title", bbox=SLIDE, exact=False)
    s.text(SLIDE_ONE)
    s.key(ESC)
    s.check(SLIDE_ONE, "impress-slide-one", bbox=SLIDE, exact=False)
    s.key(ESC)  # Leave text-edit mode before the Impress New Slide shortcut.
    s.key(CTRL, "m")
    sleep(.45)
    s.click("Click to add Title", bbox=SLIDE, exact=False)
    s.text(SLIDE_TWO)
    s.key(ESC)
    s.check(SLIDE_TWO, "impress-slide-two", bbox=SLIDE, exact=False)
    s.save_file(f"{guest}/{result.name}")
    output_ready(result)
    verify_impress(result)
    s.key(CTRL, "w")
    s.open_file(f"{guest}/{result.name}")
    # The file must contain both exact slides; display the second in slide show.
    s.wait("Impress", bbox=TITLEBAR, exact=False)
    s.key(0xffc2)  # F5: start from the first slide.
    s.check(SLIDE_ONE, "impress-reopened-slide-one", exact=False)
    s.key(RIGHT)
    s.check(SLIDE_TWO, "impress-reopened-slide-two", exact=False)
    s.key(ESC)
