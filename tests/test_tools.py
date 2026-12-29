import tempfile, zipfile, unittest, threading
from pathlib import Path
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from openpyxl import load_workbook
from su_document_tools.safety import ToolError
from su_document_tools.convert import image_convert, images_to_pdf, pdf_export, pdf_to_images, parse_pages
from su_document_tools.archives import create_zip, extract_zip
from su_document_tools.extract import Span, extract, save_text
from su_document_tools.invoice import recognize, amount
from su_document_tools.workbook import export_workbook
from su_document_tools.jobs import JobQueue
from su_document_tools.cli import main

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.d=Path(self.tmp.name)
        self.png=self.d/"a.png"
        Image.new("RGBA",(60,40),(250,30,90,90)).save(self.png)
    def tearDown(self):self.tmp.cleanup()
    def test_image_and_no_overwrite(self):
        dst=self.d/"a.webp";image_convert(self.png,dst,max_width=30)
        with Image.open(dst) as im:self.assertEqual(im.size,(30,20))
        original=dst.read_bytes()
        with self.assertRaises(ToolError):image_convert(self.png,dst)
        self.assertEqual(dst.read_bytes(),original)
        jpg=self.d/"a.jpg";image_convert(self.png,jpg)
        with Image.open(jpg) as im:self.assertEqual(im.mode,"RGB")
    def test_pdf_pipeline(self):
        p=self.d/"a.pdf";images_to_pdf([self.png,self.png],p)
        self.assertEqual(len(PdfReader(p).pages),2)
        p2=self.d/"selected.pdf";pdf_export([p],p2,[2],90,True)
        self.assertEqual(len(PdfReader(p2).pages),1)
        self.assertEqual(PdfReader(p2).pages[0].rotation,90)
        out=pdf_to_images(p,self.d,"png",[2],150)
        self.assertEqual(len(out),1)
        with Image.open(out[0]) as im:self.assertGreater(im.width,0)
        p3=self.d/"merged.pdf";pdf_export([p,p2],p3)
        self.assertEqual(len(PdfReader(p3).pages),3)
        self.assertEqual(parse_pages("1,3-5"),[1,3,4,5])
    def test_protected_pdf_refused(self):
        p=self.d/"protected.pdf";w=PdfWriter();w.add_blank_page(width=72,height=72);w.encrypt("password")
        with p.open("wb") as f:w.write(f)
        with self.assertRaises(ToolError):pdf_export([p],self.d/"result.pdf")
        self.assertFalse((self.d/"result.pdf").exists())
    def test_signature_mismatch(self):
        fake=self.d/"fake.jpg";fake.write_bytes(self.png.read_bytes())
        with self.assertRaises(ToolError):image_convert(fake,self.d/"out.png")
    def test_zip_safe(self):
        p=self.d/"a.zip";create_zip([self.png],p)
        dest=self.d/"expanded";extract_zip(p,dest)
        self.assertEqual(self.png.read_bytes(),(dest/"a.png").read_bytes())
        bad=self.d/"bad.zip"
        with zipfile.ZipFile(bad,"w") as z:z.writestr("../escape.txt","no")
        with self.assertRaises(ToolError):extract_zip(bad,self.d/"bad")
        self.assertFalse((self.d/"bad").exists())
        self.assertFalse((self.d/"escape.txt").exists())
    def test_zip_backslash_reject(self):
        bad=self.d/"bad.zip"
        with zipfile.ZipFile(bad,"w") as z:z.writestr("..\\escape.txt","oops")
        with self.assertRaises(ToolError):extract_zip(bad,self.d/"bad")
    def test_native_pdf_text_geometry(self):
        p=self.d/"doc.pdf";c=canvas.Canvas(str(p))
        c.drawString(40,700,"Supplier ID: 123-45-67890")
        c.drawString(40,660,"Supply Amount: 1000")
        c.drawString(300,660,"VAT: 100")
        c.showPage();c.drawString(40,700,"Next page");c.save()
        spans=extract(p)
        self.assertEqual({s.page for s in spans},{1,2})
        self.assertTrue(any("Supply" in s.text for s in spans))
        self.assertTrue(all(s.x1>s.x0 and s.y1>s.y0 for s in spans))
    def fixture(self):
        values=[("승인번호: SYNTH001",0,0),("작성일: 2026-01-01",0,20),("공급자 등록번호: 123-45-67891",0,40),("공급받는자 등록번호: 123-45-67891",0,60),
        ("품목",0,80),("수량",100,80),("단가",200,80),("공급가액",300,80),("세액",400,80),
        ("가상품목",0,100),("2",100,100),("500",200,100),("1,000",300,100),("100",400,100),
        ("공급가액: 1,000",0,120),("세액: 100",0,140),("합계금액: 1,100",0,160),("=2+2",0,180)]
        return [Span(1,t,x,y,x+20,y+10,.95,"synthetic") for t,x,y in values]+[Span(2,"Second page",0,0,90,15,None,"synthetic")]
    def test_invoice_workbook(self):
        spans=self.fixture();r=recognize(spans)
        self.assertEqual(r["fields"]["total"].raw,"1,100")
        self.assertEqual(len(r["items"]),1)
        self.assertFalse(any("≠" in m for _,m in r["review"]))
        p=self.d/"x.xlsx";export_workbook(spans,p,"synthetic.pdf")
        wb=load_workbook(p)
        self.assertTrue({"요약","세금계산서","품목","확인필요","원본좌표","P001","P002"}.issubset(wb.sheetnames))
        formula=[c for row in wb["원본좌표"] for c in row if c.value=="=2+2"]
        self.assertEqual(len(formula),1);self.assertEqual(formula[0].data_type,"s")
    def test_excel_trims_edges_without_shifting_cells_or_changing_source(self):
        values = ["\t  알루미늄  판  A\u3000", "\xa0 \t", "  00125  ", "  =2+2  "]
        spans = [Span(1,t,x,0,x+30,10,.91,"ocr") for x,t in zip(range(0,400,100),values)]
        spans[0].first_text = "  알루미늄 판  "
        spans.extend([Span(1,"  가  ",0,30,10,40,.91,"ocr"),
                      Span(1,"  나  ",12,30,22,40,.91,"ocr")])
        path = self.d/"trim.xlsx"
        export_workbook(spans,path,"sample.pdf")
        wb = load_workbook(path)
        self.addCleanup(wb.close)
        sheet = wb["P001"]
        self.assertEqual([c.value for c in sheet[2]],["알루미늄  판  A",None,"00125","=2+2"])
        self.assertEqual(sheet["D2"].data_type,"s")
        self.assertEqual(sheet["A3"].value,"가 | 나")
        self.assertEqual(wb["원본좌표"]["I2"].value,"알루미늄 판")
        self.assertEqual([s.text for s in spans[:4]],values)

    def test_amount_mismatch_and_lowconfidence(self):
        spans=self.fixture()
        for s in spans:
            if s.text=="합계금액: 1,100":s.text="합계금액: 1,000";s.confidence=.4
        r=recognize(spans)
        self.assertTrue(any("≠" in m for _,m in r["review"]))
        self.assertTrue(any("신뢰도" in m for _,m in r["review"]))
        self.assertIsNone(amount("1O0"))
        self.assertEqual(str(amount("(1,000)")),"-1000")
    def test_ocr_model_fail_closed(self):
        with self.assertRaisesRegex(ToolError,"OCR unavailable"):extract(self.png)
        cfg=self.d/"models.json";cfg.write_text('{"det":"no.onnx"}')
        with self.assertRaises(ToolError):extract(self.png,cfg)
    def test_docx_logical(self):
        p=self.d/"test.docx"
        xml='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Invoice</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Item</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Amount</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'
        with zipfile.ZipFile(p,"w") as z:z.writestr("word/document.xml",xml)
        spans=extract(p);self.assertEqual(len(spans),3)
        self.assertEqual(spans[1].center,spans[2].center)
        self.assertEqual(spans[0].source,"docx_logical")
        txt=self.d/"doc.txt";save_text(spans,txt)
        self.assertIn("not visual page",txt.read_text(encoding="utf-8-sig"))
    def test_searchable_image_overlay(self):
        from su_document_tools.searchable import export_searchable_pdf
        path=self.d/"search.pdf"
        export_searchable_pdf(self.png,path,[Span(1,"SYNTH",5,5,40,18,.93,"ocr")])
        self.assertIn("SYNTH",PdfReader(path).pages[0].extract_text())
        with self.assertRaises(ToolError):export_searchable_pdf(self.png,self.d/"korean.pdf",[Span(1,"가상",5,5,40,18,.95,"ocr")])
    def test_searchable_pdf_overlay(self):
        from su_document_tools.searchable import export_searchable_pdf
        source=self.d/"blank.pdf";w=PdfWriter();w.add_blank_page(width=100,height=100)
        with source.open("wb") as f:w.write(f)
        out=self.d/"overlay.pdf"
        export_searchable_pdf(source,out,[Span(1,"HELLO",5,5,40,18,.95,"ocr")])
        self.assertIn("HELLO",PdfReader(out).pages[0].extract_text())
    def test_queue_cancel(self):
        q=JobQueue();event=threading.Event();done=threading.Event()
        a=q.submit("first",lambda:event.wait(2));b=q.submit("cancel",lambda:done.set())
        self.assertTrue(q.cancel(b));event.set();q._jobs.join()
        self.assertFalse(done.is_set());self.assertEqual(q.jobs[a].state,"complete");self.assertEqual(q.jobs[b].state,"cancelled");q.close()
    def test_python_network_guard(self):
        from su_document_tools.safety import enable_offline_guard
        import socket
        enable_offline_guard()
        with self.assertRaisesRegex(ToolError,"Network access is disabled"):socket.getaddrinfo("localhost",80)
    def test_cli(self):
        out=self.d/"result.png"
        self.assertEqual(main(["image",str(self.png),str(out)]),0)
        self.assertEqual(main(["image",str(self.png),str(out)]),2)
        self.assertTrue(out.exists())

if __name__=="__main__":unittest.main()
