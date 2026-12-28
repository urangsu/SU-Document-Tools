from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import load_workbook
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
from su_document_tools.convert import split_pdf, pdf_export
from su_document_tools.page_export import export_pages
from su_document_tools.extract import extract, Span
from su_document_tools.safety import ToolError


class PageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pdf = self.root/"multi.pdf"
        c = Canvas(str(self.pdf),pagesize=(144,144))
        for n in range(1,5):
            c.drawString(10,110,f"Page {n}")
            c.showPage()
        c.save()

    def test_split_merge_and_conflicts(self):
        a,b = split_pdf(self.pdf,self.root,"1-2,3-4",True)
        self.assertEqual([len(PdfReader(path).pages) for path in (a,b)],[2,2])
        merged = self.root/"merged.pdf"
        pdf_export([b,a],merged)
        self.assertEqual([p.extract_text().strip() for p in PdfReader(merged).pages],
                         ["Page 3","Page 4","Page 1","Page 2"])
        self.assertEqual(len(split_pdf(self.pdf,self.root)),4)
        for expr in ("1,2","2-4,4","5","0"):
            with self.assertRaises(ToolError):
                split_pdf(self.pdf,self.root,expr)

    def test_excel_and_separate(self):
        dst = self.root/"book.xlsx"
        export_pages(self.pdf,dst,"xlsx",None,[1,3])
        wb = load_workbook(dst)
        self.assertIn("P001",wb.sheetnames)
        self.assertIn("P003",wb.sheetnames)
        self.assertNotIn("P002",wb.sheetnames)
        self.assertEqual(wb["P003"]["A2"].value,"Page 3")
        files = export_pages(self.pdf,self.root,"xlsx",None,[2,4],separate=True)
        self.assertEqual([f.name for f in files],["multi_P0002.xlsx","multi_P0004.xlsx"])
        self.assertEqual(load_workbook(files[1])["P004"]["A2"].value,"Page 4")

    def test_crop_only_selected_pages_and_restore_coordinates(self):
        calls = []
        def read(im, engine, n, scale):
            calls.append((im.size,n))
            return [Span(n,"amount",0,0,12,12,.91,"ocr")]
        with patch("su_document_tools.extract.ocr_engine"), patch("su_document_tools.extract.read_scan",read):
            spans = extract(self.pdf,"model",pages=[2,4],region=(.25,.5,.75,1))
        self.assertEqual(calls,[((300,300),2),((300,300),4)])
        self.assertAlmostEqual(spans[0].x0,36)
        self.assertAlmostEqual(spans[1].y0,72)
        with self.assertRaises(ToolError):
            extract(self.pdf,"model",region=(.5,.5,.1,.1))
