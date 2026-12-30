import unittest
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from su_document_tools.extract import read_scan, Span


class ScanTests(unittest.TestCase):
    def test_screen_separators(self):
        from PIL import ImageDraw
        from su_document_tools.extract import read_screen
        try:
            import cv2
        except ImportError:
            self.skipTest("optional OCR dependencies")
        image=Image.new("RGB",(105,22),"white")
        draw=ImageDraw.Draw(image)
        for sep in ("/",chr(92)):
            image.paste("white",(0,0,105,22))
            for x in (16,55):
                draw.line((x,5,x+4,16) if sep!= "/" else (x+4,5,x,16),fill="black")
            original="D:IFilesIReport"
            s=Span(1,original,0,0,105,22,.98,"ocr")
            engine=SimpleNamespace(recognize_txt=lambda crops: SimpleNamespace(
                txts=["D:","D:","Files","Files","Report","Report"],scores=[.99]*6))
            with patch("su_document_tools.extract.read_scan",return_value=[s]):
                out=read_screen(image,engine)
            self.assertEqual(out[0].text,sep.join(["D:","Files","Report"]))
            self.assertEqual(out[0].first_text,original)

    def test_screen_does_not_guess_missing_slashes(self):
        from su_document_tools.extract import read_screen
        s=Span(1,"D:Files_Report",0,0,105,22,.98,"ocr")
        with patch("su_document_tools.extract.read_scan",return_value=[s]):
            self.assertEqual(read_screen(Image.new("RGB",(105,22),"white"),None)[0].text,"D:Files_Report")

    def test_wide_capture_preserves_coordinates(self):
        try:
            import numpy
        except ImportError:
            self.skipTest("optional OCR dependencies")
        from su_document_tools.extract import ocr_image
        def engine(image):
            self.assertEqual(image.shape, (300, 850, 3))
            return SimpleNamespace(boxes=[[(20, 102), (160, 142)], [(8, 2), (20, 9)]],
                                   txts=["한글", "noise"], scores=[.98, .7])
        spans = ocr_image(Image.new("RGB", (850, 135)), engine, 2, 2)
        self.assertEqual(spans, [Span(2, "한글", 10, 10, 80, 30, .98, "ocr")])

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
