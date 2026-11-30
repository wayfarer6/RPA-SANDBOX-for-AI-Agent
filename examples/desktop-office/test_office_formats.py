from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from gui_office_flows import calc_cell
from office_formats import (CALC_ROWS, SLIDE_ONE, SLIDE_TWO, WRITER_BASE, WRITER_EDIT,
                            tag, verify_calc_table, verify_impress, verify_writer_file)


MIME = {
    "spreadsheet": "application/vnd.oasis.opendocument.spreadsheet",
    "presentation": "application/vnd.oasis.opendocument.presentation",
    "text": "application/vnd.oasis.opendocument.text",
}


def write_odf(path, kind, content):
    r = ET.Element(tag("office", "document-content"))
    body = ET.SubElement(r, tag("office", "body"))
    doc = ET.SubElement(body, tag("office", kind))
    content(doc)
    with ZipFile(path, "w") as file:
        file.writestr("mimetype", MIME[kind])
        file.writestr("content.xml", ET.tostring(r))


def text(parent, value):
    ET.SubElement(parent, tag("text", "p")).text = value


def sample_sheet(doc, *, formula=True, edited=True):
    values = list(CALC_ROWS)
    if edited:
        values[3:5] = [("Gamma", 100), ("Total", 1640)]
    table = ET.SubElement(doc, tag("table", "table"))
    for i, (left, right) in enumerate(values):
        row = ET.SubElement(table, tag("table", "table-row"))
        text(ET.SubElement(row, tag("table", "table-cell")), left)
        cell = ET.SubElement(row, tag("table", "table-cell"))
        if isinstance(right, str):
            text(cell, right)
        else:
            cell.set(tag("office", "value"), str(right))
        if i == 4 and formula:
            cell.set(tag("table", "formula"), "of:=SUM([.B2:.B4])")
    row = ET.SubElement(table, tag("table", "table-row"))
    row.set(tag("table", "number-rows-repeated"), "1048570")


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "fixture.odf"

    def test_writer_order_and_extra_paragraph(self):
        write_odf(self.path, "text", lambda doc: (text(doc, WRITER_BASE), text(doc, WRITER_EDIT)))
        verify_writer_file(self.path, edited=True)
        with self.assertRaisesRegex(ValueError, "paragraphs"):
            verify_writer_file(self.path, edited=False)

    def test_impress_slide_order(self):
        def slides(doc, titles):
            for title in titles:
                text(ET.SubElement(doc, tag("draw", "page")), title)
        write_odf(self.path, "presentation", lambda doc: slides(doc, (SLIDE_ONE, SLIDE_TWO)))
        verify_impress(self.path)
        write_odf(self.path, "presentation", lambda doc: slides(doc, (SLIDE_TWO, SLIDE_ONE)))
        with self.assertRaisesRegex(ValueError, "slide count"):
            verify_impress(self.path)

    def test_calc_rejects_replaced_formula(self):
        write_odf(self.path, "spreadsheet", lambda doc: sample_sheet(doc, formula=False))
        with self.assertRaisesRegex(ValueError, "SUM formula"):
            verify_calc_table(self.path)

    def test_calc_requires_recalculation(self):
        write_odf(self.path, "spreadsheet", lambda doc: sample_sheet(doc, edited=False))
        verify_calc_table(self.path, edited=False)
        with self.assertRaisesRegex(ValueError, "B4"):
            verify_calc_table(self.path, edited=True)

    def test_calc_target_cell_uses_keyboard_only(self):
        class Trace:
            def __init__(self):
                self.events = []
            def key(self, *key):
                self.events.append(("key", *key))
            def text(self, value):
                self.events.append(("text", value))
        screen = Trace()
        calc_cell(screen, 3, 1, 100)
        self.assertEqual(screen.events, [("key", 0xffe3, 0xff50), ("key", 0xff54), ("key", 0xff54),
                                        ("key", 0xff54), ("key", 0xff53), ("text", "100"), ("key", 0xff0d)])


if __name__ == "__main__":
    unittest.main()
