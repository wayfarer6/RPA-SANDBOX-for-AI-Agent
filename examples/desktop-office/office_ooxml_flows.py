"""Export the verified LibreOffice fixtures as genuine DOCX, XLSX and PPTX files."""
from pathlib import Path, PurePosixPath
import argparse
import posixpath
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from office_formats import (WRITER_BASE, WRITER_EDIT, SLIDE_ONE, SLIDE_TWO,
                            verify_writer_file, verify_calc_table, verify_impress)

FORMATS = {
    "writer": ("writer-edited.odt", "word-demo.docx", "Office Open XML Text", verify_writer_file),
    "calc": ("calc-edited.ods", "excel-demo.xlsx", "Calc Office Open XML", verify_calc_table),
    "impress": ("impress-edited.odp", "powerpoint-demo.pptx", "Impress MS PowerPoint 2007 XML", verify_impress),
}
NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}
TYPES = {
    "writer": ("/word/document.xml", "wordprocessingml.document"),
    "calc": ("/xl/workbook.xml", "spreadsheetml.sheet"),
    "impress": ("/ppt/presentation.xml", "presentationml.presentation"),
}


def xml(pkg, part):
    item = pkg.getinfo(part)
    if item.file_size > 4_000_000:
        raise ValueError(f"Unexpectedly large OOXML demo part: {part}")
    return ET.fromstring(pkg.read(item))


def rel_target(pkg, root, source, rid, prefix):
    p = PurePosixPath(source)
    rels = xml(pkg, str(p.parent / "_rels" / (p.name + ".rels")))
    match = [r for r in rels.findall("rel:Relationship", NS) if r.get("Id") == rid]
    if len(match) != 1 or match[0].get("TargetMode") == "External":
        raise ValueError(f"Missing or external OOXML part: {rid}")
    target = match[0].get("Target", "")
    path = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join(root, target))
    if not path.startswith(prefix) or not path.endswith(".xml"):
        raise ValueError("Unexpected OOXML relationship target")
    return path


def joined(node, selector):
    return "".join(element.text or "" for element in node.findall(selector, NS))


def validate_package(path, scenario):
    with ZipFile(path) as pkg:
        part, content_type = TYPES[scenario]
        types = xml(pkg, "[Content_Types].xml")
        expected = f"application/vnd.openxmlformats-officedocument.{content_type}.main+xml"
        if not any(t.get("PartName") == part and t.get("ContentType") == expected
                   for t in types.findall("ct:Override", NS)):
            raise ValueError("Not the requested Microsoft Office format")
        if any(n.rsplit("/", 1)[-1].casefold() == "vbaproject.bin" for n in pkg.namelist()):
            raise ValueError("Macro-enabled output is outside this demo")
        root = xml(pkg, part[1:])
        if scenario == "writer":
            actual = [joined(p, ".//w:t") for p in root.findall("w:body/w:p", NS)]
            if [p for p in actual if p] != [WRITER_BASE, WRITER_EDIT]:
                raise ValueError("DOCX paragraphs differ from the verified source")
        elif scenario == "calc":
            sheets = root.findall("x:sheets/x:sheet", NS)
            if len(sheets) != 1:
                raise ValueError("Unexpected number of XLSX worksheets")
            sheet = rel_target(pkg, "xl", "xl/workbook.xml",
                               sheets[0].get(f"{{{NS['r']}}}id"), "xl/worksheets/")
            cells = {c.get("r"):c for c in xml(pkg, sheet).findall(".//x:c", NS)}
            strings = ([joined(item, ".//x:t") for item in xml(pkg, "xl/sharedStrings.xml").findall("x:si", NS)]
                       if "xl/sharedStrings.xml" in pkg.namelist() else [])
            def cell_value(address):
                cell = cells[address]
                if cell.get("t") == "inlineStr":
                    return joined(cell, ".//x:t")
                value = cell.findtext("x:v", "", NS)
                return strings[int(value)] if cell.get("t") == "s" else value
            for y, label in enumerate(("Item", "Alpha", "Beta", "Gamma", "Total"), 1):
                if cell_value(f"A{y}") != label:
                    raise ValueError(f"Wrong XLSX label in A{y}")
            if cell_value("B1") != "Amount" or any(float(cell_value(f"B{y}")) != value
                                for y, value in enumerate((1200, 340, 100, 1640), 2)):
                raise ValueError("XLSX amounts or cached total changed")
            formula = cells["B5"].findtext("x:f", "", NS).replace("$", "").upper().lstrip("=")
            if formula != "SUM(B2:B4)":
                raise ValueError("XLSX B5 is missing the live SUM formula")
        else:
            slides = root.findall("p:sldIdLst/p:sldId", NS)
            if len(slides) != 2:
                raise ValueError("PPTX must contain two slides")
            actual = []
            for slide in slides:
                name = rel_target(pkg, "ppt", "ppt/presentation.xml",
                                  slide.get(f"{{{NS['r']}}}id"), "ppt/slides/")
                actual.append(joined(xml(pkg, name), ".//a:t"))
            if actual != [SLIDE_ONE, SLIDE_TWO]:
                raise ValueError("PPTX slide title or slide order changed")


def files(scenario, source_dir, output_dir):
    original, result, _, verify_odf = FORMATS[scenario]
    source, target = source_dir / original, output_dir / result
    if source.is_symlink() or target.exists() or target.is_symlink():
        raise ValueError("Use the fixture source and a clean output name")
    verify_odf(source, True)
    return source, target


def run_export(uno, desk, scenario, source_dir, output_dir):
    from cli_office_flows import checksum, document, save
    source, target = files(scenario, source_dir, output_dir)
    original = (source.stat().st_mtime_ns, checksum(source))
    with document(uno, desk, source.as_uri()) as doc:
        save(doc, uno, target, FORMATS[scenario][2])
    validate_package(target, scenario)
    with document(uno, desk, target.as_uri()):
        validate_package(target, scenario)
    if (source.stat().st_mtime_ns, checksum(source)) != original:
        raise RuntimeError("Source ODF timestamp or bytes changed")
    print(f"VERIFIED {scenario}: {target.name} (OOXML, source preserved, reopened)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("all", *FORMATS))
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        import uno
    except ImportError:
        parser.exit(2, "Run with the guest's /usr/bin/python3 and python3-uno.\n")
    from cli_office_flows import desktop
    source_dir, output_dir = args.source_dir.resolve(), args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    stages = tuple(FORMATS) if args.scenario == "all" else (args.scenario,)
    for stage in stages:
        files(stage, source_dir, output_dir)
    with desktop(uno, "soffice") as desk:
        for stage in stages:
            run_export(uno, desk, stage, source_dir, output_dir)


if __name__ == "__main__":
    main()
