"""LibreOffice UNO CLI (no MCP). Run in a dedicated guest with python3-uno."""
import argparse
from contextlib import contextmanager
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from uuid import uuid4

from office_formats import (CALC_ROWS, SLIDE_ONE, SLIDE_TWO, WRITER_BASE, WRITER_EDIT,
                            verify_calc_table, verify_impress, verify_writer_file)


def property_value(uno, name, value):
    result = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
    result.Name = name
    result.Value = value
    return result


@contextmanager
def desktop(uno, executable):
    with TemporaryDirectory(prefix="office-cli-profile-") as tmp:
        pipe = "office-demo-" + uuid4().hex
        command = [executable, f"-env:UserInstallation={Path(tmp).as_uri()}",
                   "--headless", "--nologo", "--nodefault", "--norestore", "--nofirststartwizard",
                   f"--accept=pipe,name={pipe};urp;StarOffice.ServiceManager"]
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL)
        try:
            local = uno.getComponentContext()
            resolver = local.ServiceManager.createInstanceWithContext(
                "com.sun.star.bridge.UnoUrlResolver", local)
            deadline = monotonic() + 20
            while True:
                if process.poll() is not None:
                    raise RuntimeError("LibreOffice closed before the UNO pipe was ready")
                try:
                    remote = resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                    break
                except uno.getClass("com.sun.star.connection.NoConnectException") as exc:
                    if monotonic() >= deadline:
                        raise RuntimeError("The local UNO pipe did not open") from exc
                    sleep(.25)
            yield remote.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", remote)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


@contextmanager
def document(uno, desk, url):
    hide = property_value(uno, "Hidden", True)
    no_macros = property_value(uno, "MacroExecutionMode", 0)   # NEVER_EXECUTE
    no_update = property_value(uno, "UpdateDocMode", 0)        # NO_UPDATE
    doc = desk.loadComponentFromURL(url, "_blank", 0, (hide, no_macros, no_update))
    if doc is None:
        raise RuntimeError(f"LibreOffice could not open {url}")
    try:
        yield doc
    finally:
        doc.close(True)


def save(doc, uno, path, name):
    if path.exists():
        raise FileExistsError(path)
    doc.storeAsURL(path.as_uri(), (property_value(uno, "FilterName", name),
                                 property_value(uno, "Overwrite", False)))


def add_slide_text(uno, doc, slide, title):
    shape = doc.createInstance("com.sun.star.drawing.TextShape")
    pos = uno.createUnoStruct("com.sun.star.awt.Point")
    pos.X, pos.Y = 1700, 1300
    size = uno.createUnoStruct("com.sun.star.awt.Size")
    size.Width, size.Height = 21000, 3500
    shape.setPosition(pos)
    shape.setSize(size)
    slide.add(shape)
    shape.String = title
    cursor = shape.createTextCursor()
    cursor.gotoEnd(True)
    cursor.CharHeight = 28.0


def edit_writer(doc):
    text = doc.getText()
    cursor = text.createTextCursor()
    cursor.gotoEnd(False)
    text.insertControlCharacter(cursor, 0, False)
    text.insertString(cursor, WRITER_EDIT, False)


def initial_calc(doc):
    sheet = doc.getSheets().getByIndex(0)
    for y, (a, b) in enumerate(CALC_ROWS):
        sheet.getCellByPosition(0, y).String = a
        cell = sheet.getCellByPosition(1, y)
        if isinstance(b, str):
            cell.String = b
        elif y == 4:
            cell.Formula = "=SUM(B2:B4)"
        else:
            cell.Value = b
    doc.calculateAll()


def edit_calc(doc):
    doc.getSheets().getByIndex(0).getCellRangeByName("B4").Value = 100
    doc.calculateAll()


def initial_impress(uno, doc):
    slide = doc.getDrawPages().getByIndex(0)
    while slide.getCount():
        slide.remove(slide.getByIndex(0))
    add_slide_text(uno, doc, slide, SLIDE_ONE)


def edit_impress(uno, doc):
    page = doc.getDrawPages().insertNewByIndex(1)
    while page.getCount():
        page.remove(page.getByIndex(0))
    add_slide_text(uno, doc, page, SLIDE_TWO)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(uno, desk, work, scenario):
    modes = {
        "writer": ("swriter", "odt", "writer8", lambda d: setattr(d.getText(), "String", WRITER_BASE),
                   edit_writer, verify_writer_file),
        "calc": ("scalc", "ods", "calc8", initial_calc, edit_calc, verify_calc_table),
        "impress": ("simpress", "odp", "impress8", lambda d: initial_impress(uno, d),
                    lambda d: edit_impress(uno, d), verify_impress),
    }
    module, ext, name, create, edit, validate = modes[scenario]
    original = work / f"{scenario}-original.{ext}"
    edited = work / f"{scenario}-edited.{ext}"
    for path in (original, edited):
        if path.exists():
            raise FileExistsError(f"Use a clean demo folder: {path.name} exists")
    with document(uno, desk, f"private:factory/{module}") as doc:
        create(doc)
        save(doc, uno, original, name)
    validate(original, False)
    before = checksum(original)
    with document(uno, desk, original.as_uri()) as copy:
        edit(copy)
        save(copy, uno, edited, name)
    with document(uno, desk, edited.as_uri()):
        validate(edited, True)
    if checksum(original) != before:
        raise RuntimeError("Original document changed while editing the copy")
    print(f"VERIFIED {scenario}: {original.name} -> {edited.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("all", "writer", "calc", "impress"))
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--soffice", default="soffice")
    args = parser.parse_args()
    try:
        import uno
    except ImportError:
        parser.exit(2, "Run with the guest's /usr/bin/python3 and install python3-uno.\n")
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    scenarios = ("writer", "calc", "impress") if args.scenario == "all" else (args.scenario,)
    print("Workflow: LibreOffice UNO CLI (no MCP)")
    with desktop(uno, args.soffice) as desk:
        for scenario in scenarios:
            run(uno, desk, work, scenario)


if __name__ == "__main__":
    main()
