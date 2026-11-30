"""Small independent ODF assertions shared by the GUI and CLI demo drivers."""
from xml.etree import ElementTree as ET
from zipfile import ZipFile

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
}
WRITER_BASE = "RPA Sandbox Writer demo"
WRITER_EDIT = "Verified edit in the copied document"
SLIDE_ONE = "RPA Sandbox Impress demo"
SLIDE_TWO = "Verified from saved file"
CALC_ROWS = (("Item", "Amount"), ("Alpha", 1200), ("Beta", 340), ("Gamma", 75), ("Total", 1615))


def tag(ns, name):
    return f"{{{NS[ns]}}}{name}"


def data(path, kind):
    mime = {
        "text": "application/vnd.oasis.opendocument.text",
        "presentation": "application/vnd.oasis.opendocument.presentation",
        "spreadsheet": "application/vnd.oasis.opendocument.spreadsheet",
    }[kind]
    with ZipFile(path) as z:
        if z.read("mimetype").decode() != mime:
            raise ValueError(f"Not an ODF {kind} document: {path.name}")
        root = ET.fromstring(z.read("content.xml"))
    body = root.find(f"./office:body/office:{kind}", NS)
    if body is None:
        raise ValueError(f"Missing ODF document body: {path.name}")
    return body


def paragraphs(node):
    return ["".join(p.itertext()).strip() for p in node.findall(".//text:p", NS)
            if "".join(p.itertext()).strip()]


def verify_writer_file(path, edited):
    if paragraphs(data(path, "text")) != [WRITER_BASE] + ([WRITER_EDIT] if edited else []):
        raise ValueError("Writer paragraphs differ from fixture expectations")


def verify_impress(path, edited=True):
    pages = data(path, "presentation").findall("./draw:page", NS)
    expected = (SLIDE_ONE, SLIDE_TWO) if edited else (SLIDE_ONE,)
    if len(pages) != len(expected) or any(
        paragraphs(page) != [title] for page, title in zip(pages, expected)
    ):
        raise ValueError("Impress slide count, order, or text differs from expected output")


def calc_rows(path):
    """Read at most five by two cells even when ODF compresses blank runs."""
    sheet = data(path, "spreadsheet").find("./table:table", NS)
    if sheet is None:
        raise ValueError("Missing spreadsheet sheet")
    for row in sheet.findall("./table:table-row", NS):
        cells = []
        for cell in row.findall("./table:table-cell", NS):
            cells.extend([cell] * min(2, int(cell.get(tag("table", "number-columns-repeated"), 1))))
            if len(cells) >= 2:
                break
        repeat = min(5, int(row.get(tag("table", "number-rows-repeated"), 1)))
        for _ in range(repeat):
            yield cells[:2]


def verify_calc_table(path, edited=True):
    from itertools import islice
    rows = list(islice(calc_rows(path), 5))
    expected = list(CALC_ROWS)
    if edited:
        expected[3] = ("Gamma", 100)
        expected[4] = ("Total", 1640)
    if len(rows) != len(expected):
        raise ValueError("Missing expected Calc rows")
    for y, (cells, (left, right)) in enumerate(zip(rows, expected), 1):
        if len(cells) != 2 or paragraphs(cells[0]) != [left]:
            raise ValueError(f"Calc A{y} label differs from expected output")
        if isinstance(right, str):
            if paragraphs(cells[1]) != [right]:
                raise ValueError(f"Calc B{y} text differs from expected output")
        elif float(cells[1].get(tag("office", "value"), "nan")) != right:
            raise ValueError(f"Calc B{y} numeric value differs from expected output")
    formula = rows[4][1].get(tag("table", "formula"), "").upper().replace("$", "")
    if formula not in ("OF:=SUM([.B2:.B4])", "OOOC:=SUM([.B2:.B4])"):
        raise ValueError("Calc B5 should preserve the SUM formula, not a pasted total")
