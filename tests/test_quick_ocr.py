import unittest
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from su_document_tools.extract import read_scan, Span


class ScanTests(unittest.TestCase):
    def test_retry_keeps_geometry_and_first_text(self):
        try:
            import numpy
        except ImportError:
            self.skipTest("optional OCR dependencies")
        class Engine:
            def __call__(self, image):
                self.shape = image.shape
                if self.shape[0] == 70:
                    return SimpleNamespace(boxes=None)
                return SimpleNamespace(boxes=[[(4, 4), (64, 24)]], txts=["bad"], scores=[.4])

            def recognize_txt(self, crops):
                return SimpleNamespace(txts=["good", "good"], scores=[.96, .97])

        engine = Engine()
        spans = read_scan(Image.new("RGBA", (100, 70)), engine, 3, 2)
        self.assertEqual(engine.shape, (140, 200, 3))
        self.assertEqual(spans, [Span(3, "good", 1, 1, 16, 6, .4, "ocr", "bad")])
        with patch.object(engine, "recognize_txt", return_value=SimpleNamespace(
                txts=["a","b"], scores=[.99,.99])):
            self.assertEqual(read_scan(Image.new("RGB", (100, 70)), engine)[0].text, "bad")

    def test_confident_small_amount_keeps_original_scale(self):
        good = [Span(1,"합계금액3,265,900",10,18,385,86,.92,"ocr")]
        with patch("su_document_tools.extract.ocr_image", return_value=good) as ocr:
            self.assertEqual(read_scan(Image.new("RGB",(650,150)),None),good)
            ocr.assert_called_once()

    def test_mixed_pdf_opt_in(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from reportlab.pdfgen.canvas import Canvas
        from su_document_tools.extract import extract
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"mixed.pdf"
            pdf = Canvas(str(path), pagesize=(144,144))
            pdf.drawString(10,10,"footer")
            pdf.save()
            self.assertEqual(extract(path)[0].text, "footer")
            with patch("su_document_tools.extract.ocr_engine"), patch(
                    "su_document_tools.extract.read_scan", return_value=[
                        Span(1,"scan",1,1,25,25,.94,"ocr")]) as scan:
                self.assertEqual(extract(path, "model", force_pdf=True)[0].text, "scan")
                self.assertEqual(scan.call_args.args[0].size, (600,600))
