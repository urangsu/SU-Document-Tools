"""Headless native UI integration tests; optional Qt dependency."""
import os, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
try:
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt,QMimeData,QUrl,QPointF
    from PySide6.QtGui import QDragEnterEvent,QDropEvent
    from PySide6.QtTest import QTest
    from su_document_tools.qt_ui import Window,ActionCard,configure_application
except ImportError:
    QApplication=None

@unittest.skipIf(QApplication is None,"Optional PySide6 not installed")
class QtUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        configure_application(cls.app)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name)
        self.w=Window();self.w.show();QTest.qWait(80)
        self.w.motion=False
    def tearDown(self):
        self.wait_until(lambda: not any(j.state=="running" for j in self.w.queue.jobs.values()),timeout=4)
        self.w.close();QTest.qWait(15);self.tmp.cleanup()
    @staticmethod
    def wait_until(fn,timeout=5):
        start=time.monotonic()
        while not fn():
            if time.monotonic()-start>timeout:return False
            QApplication.processEvents();time.sleep(.025)
        return True
    def test_navigation_and_theme(self):
        for name,b in self.w.nav_buttons.items():
            QTest.mouseClick(b,Qt.MouseButton.LeftButton)
            self.assertEqual(self.w.selected_page,name)
            self.assertIs(self.w.stack.currentWidget(),self.w.pages[name])
        self.w.toggle_theme();self.assertEqual(self.w.theme["bg"],"#F2F5F6")
        self.w.toggle_theme();self.assertEqual(self.w.theme["bg"],"#141920")
    def test_conversion_click_and_queue(self):
        from PIL import Image
        source=self.d/"synthetic.png";Image.new("RGB",(40,30),(60,120,200)).save(source)
        self.w.select_files([source]);out=self.d/"new.webp"
        self.w.navigate("Home",False)
        card=self.w.findChild(ActionCard,"card_webp")
        with patch.object(self.w,"save",return_value=out):
            QTest.mouseClick(card,Qt.MouseButton.LeftButton)
        self.assertTrue(self.wait_until(lambda:out.exists() and any(j.state=="complete" for j in self.w.queue.jobs.values())))
        with Image.open(out) as im:self.assertEqual(im.format,"WEBP")
        self.w.navigate("Queue",False);self.assertEqual(self.w.queue_table.rowCount(),1);self.assertEqual(self.w.queue_table.item(0,1).text(),"완료")
    def test_drag_drop_local_file(self):
        p=self.d/"fixture.txt";p.write_text("test")
        mime=QMimeData();mime.setUrls([QUrl.fromLocalFile(str(p))])
        evt=QDragEnterEvent(self.w.drop.rect().center(),Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
        self.w.drop.dragEnterEvent(evt);self.assertTrue(evt.isAccepted())
        e=QDropEvent(QPointF(10,10),Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
        self.w.drop.dropEvent(e);self.assertTrue(e.isAccepted());self.assertEqual(self.w.sources,[p])
    def test_invoice_async_review_and_excel(self):
        from reportlab.pdfgen.canvas import Canvas
        from openpyxl import load_workbook
        src=self.d/"synthetic-invoice.pdf";c=Canvas(str(src),pagesize=(420,500))
        for i,t in enumerate(["Approval No: SYNTH","Issue Date: 2026-01-01","Supplier ID: 123-45-67891","Buyer ID: 123-45-67891","Supply Amount: 1000","VAT: 100","Total Amount: 1100"]):
            c.drawString(20,470-i*35,t)
        c.save()
        self.w.select_files([src]);self.w.navigate("Invoice",False);self.w.run_invoice()
        self.assertTrue(self.wait_until(lambda:self.w.current_review is not None,timeout=6))
        self.assertGreaterEqual(self.w.field_table.rowCount(),5)
        self.assertGreater(self.w.source_table.rowCount(),0)
        self.assertFalse(self.w.preview.pixmap().isNull())
        out=self.d/"review.xlsx"
        with patch.object(self.w,"save",return_value=out):self.w.export_review()
        self.assertTrue(self.wait_until(lambda:out.exists(),timeout=5))
        self.assertIn("P001",load_workbook(out).sheetnames)
    def test_quick_palette_keyboard(self):
        from PIL import Image
        p=self.d/"quick.png";Image.new("RGB",(20,20)).save(p)
        self.w.select_files([p]);self.w.open_palette();self.app.processEvents()
        card=self.w.palette.findChild(ActionCard,"card_p_webp");out=self.d/"quick.webp"
        with patch.object(self.w,"save",return_value=out):
            QTest.keyClick(card,Qt.Key.Key_Return)
        self.assertTrue(self.wait_until(lambda:out.exists()))
        self.assertFalse(self.w.palette.isVisible())
    def test_motion_transition(self):
        self.w.motion=True;self.w.navigate("Convert",True);QTest.qWait(260)
        self.assertAlmostEqual(self.w.pages["Convert"].graphicsEffect().opacity(),1.0,places=2)
        card=self.w.findChild(ActionCard,"card_cvwebp");card.animate(1.0);QTest.qWait(240)
        self.assertAlmostEqual(card.hover,1.,places=2)

if __name__=="__main__":unittest.main()
