import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from gui_ooxml_flows import guest_dir
from office_formats import WRITER_BASE, WRITER_EDIT
from office_ooxml_flows import NS, rel_target, validate_package


class OOXMLTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def test_docx_package_reads_real_wordprocessing_parts(self):
        path = self.work / "fake.docx"
        with ZipFile(path, "w") as f:
            f.writestr("[Content_Types].xml", f'<Types xmlns="{NS["ct"]}"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            f.writestr("word/document.xml", f'<w:document xmlns:w="{NS["w"]}"><w:body><w:p><w:r><w:t>{WRITER_BASE}</w:t></w:r></w:p><w:p><w:r><w:t>{WRITER_EDIT}</w:t></w:r></w:p></w:body></w:document>')
        validate_package(path, "writer")
        with self.assertRaisesRegex(ValueError, "requested Microsoft Office format"):
            validate_package(path, "impress")

    def test_reject_external_relationship(self):
        path = self.work / "fake.xlsx"
        with ZipFile(path,"w") as f:
            f.writestr("xl/_rels/workbook.xml.rels",f'<Relationships xmlns="{NS["rel"]}"><Relationship Id="rId1" Target="https://example.invalid/outside" TargetMode="External"/></Relationships>')
        with ZipFile(path) as f, self.assertRaisesRegex(ValueError,"external OOXML part"):
            rel_target(f,"xl","xl/workbook.xml","rId1","xl/worksheets/")

    def test_guest_path_requires_explicit_local_fixture_dir(self):
        self.assertEqual(str(guest_dir("/home/demo/office-test")),"/home/demo/office-test")
        for p in ("../test", "/home/../other", "https://example.invalid"):
            with self.assertRaises(ValueError):
                guest_dir(p)


if __name__ == "__main__":
    unittest.main()
