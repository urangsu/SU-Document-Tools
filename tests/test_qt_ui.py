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
        from PySide6.QtCore import QSettings
        def settings(*args):
            return QSettings(str(self.d/"preferences.ini"), QSettings.IniFormat)
        for module in ("toolbar", "radial"):
            mock = patch("su_document_tools."+module+".QSettings", side_effect=settings)
            mock.start()
            self.addCleanup(mock.stop)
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
        self.assertEqual(self.w.theme["bg"],"#FFFFFF")
        self.w.toggle_theme();self.assertEqual(self.w.theme["bg"],"#141920")
        self.w.toggle_theme();self.assertEqual(self.w.theme["bg"],"#FFFFFF")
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
        self.w.motion=True;self.w.navigate("Convert",True)
        self.assertTrue(self.wait_until(lambda:self.w.pages["Convert"].graphicsEffect().opacity()>=.999))
        self.assertAlmostEqual(self.w.pages["Convert"].graphicsEffect().opacity(),1.0,places=2)
        card=self.w.findChild(ActionCard,"card_cvwebp");card.animate(1.0)
        self.assertTrue(self.wait_until(lambda:card.hover>=.999))
        self.assertAlmostEqual(card.hover,1.,places=2)

    def test_ring_batch_background(self):
        from PySide6.QtCore import QPoint
        from su_document_tools.radial import segment
        self.assertEqual([segment(*xy) for xy in [(0,-125),(125,0),(0,125),(-125,0),(0,0)]],
                         [0,2,4,6,-1])
        files = [self.d/"one.txt", self.d/"two.txt"]
        for f in files:
            f.write_text(f.stem)
        self.w.select_files(files)
        ring = self.w.desktop.ring
        ring.popup(QPoint(400,400))
        QTest.qWait(20)
        self.assertFalse(ring.grab().isNull())
        with patch("su_document_tools.qt_ui.QFileDialog.getExistingDirectory", return_value=str(self.d)):
            QTest.mouseClick(ring, Qt.LeftButton, pos=QPoint(184,60))
        self.w.background()
        self.assertTrue(self.wait_until(lambda:len(self.w.outputs)==2 and all(
            job.state=="complete" for job in self.w.queue.jobs.values())))
        for f in files:
            self.assertIn(f.stem, (self.d/(f.stem+"_OCR.txt")).read_text(encoding="utf-8-sig"))
        self.w.desktop.restore()
        self.w.replace_files([])
        self.assertFalse(self.w.sources)

    def test_clipboard_image_is_in_memory(self):
        from PySide6.QtGui import QImage
        from su_document_tools.extract import Span
        image = QImage(110,70,QImage.Format_RGB32)
        image.fill(Qt.white)
        self.app.clipboard().setImage(image)
        self.w.model="test"
        with patch("su_document_tools.qt_ui.ocr_engine"), patch(
                "su_document_tools.qt_ui.read_scan", return_value=[
                    Span(1,"금액",1,2,3,4,.5,"ocr","원본")]):
            self.w.navigate("Invoice",False)
            self.w.clipboard_ocr()
            self.assertTrue(self.wait_until(lambda:self.w.current_review is not None))
            self.assertEqual(self.w.source_table.item(0,4).text(), "원본")
        self.app.clipboard().clear()

    def test_instant_ocr(self):
        from PySide6.QtGui import QImage
        from su_document_tools.extract import Span
        image=QImage(320,180,QImage.Format_RGB32)
        image.fill(Qt.white)
        self.app.clipboard().setImage(image)
        self.w.model="test"
        with patch("su_document_tools.extract.ocr_engine"), patch("su_document_tools.extract.read_scan",
                return_value=[Span(1,"한글 ABC 123",1,2,3,4,.99,"ocr")]):
            self.w.handle_filee("su-paste",[])
            panel=self.w.instant
            self.assertTrue(self.wait_until(lambda:panel.copy.isEnabled()))
            self.assertEqual(self.w.selected_page,"OCR")
            self.assertFalse(panel.preview.original.isNull())
            panel.copy_text()
            self.assertEqual(self.app.clipboard().text(),"한글 ABC 123")
            old=panel.generation
            panel.clear()
            panel.show_result(old,"stale","old")
            self.assertEqual(panel.editor.toPlainText(),"")
        self.app.clipboard().clear()

    def test_default_alt_right_click(self):
        from unittest.mock import MagicMock
        from su_document_tools.right_click import RightClick, DOWN, UP
        ctrl = self.w.desktop
        self.assertEqual(ctrl.combo.currentText(),"Alt + 우클릭")
        ctrl.api = MagicMock()
        ctrl.api.GetForegroundWindow.return_value = 123
        hook = RightClick(ctrl)
        ctrl.api.GetAsyncKeyState.return_value = 0
        self.assertFalse(hook.consume(DOWN))
        self.assertFalse(hook.consume(UP))
        ctrl.api.GetAsyncKeyState.side_effect = lambda key: 0x8000 if key == 0x11 else 0
        self.assertFalse(hook.consume(DOWN))
        self.assertFalse(hook.consume(UP))
        ctrl.api.GetAsyncKeyState.side_effect = lambda key: 0x8000 if key == 0x12 else 0
        with patch.object(ctrl, "open_at") as show:
            self.assertTrue(hook.consume(DOWN))
            self.assertTrue(hook.consume(UP))
            self.assertFalse(hook.consume(UP))
            self.app.processEvents()
            show.assert_called_once()
        ctrl.combo.setCurrentIndex(1)
        self.assertEqual(ctrl.settings.value("click"),"Ctrl")

    def test_shortcut_release_opens_once(self):
        from unittest.mock import MagicMock
        ctrl = self.w.desktop
        ctrl.api = MagicMock()
        ctrl.api.GetForegroundWindow.return_value = 123
        ctrl.api.GetAsyncKeyState.side_effect = [32768,32768,0,0,32768,0,0]
        with patch.object(ctrl.combo,"currentIndex",return_value=1), patch(
                "su_document_tools.radial.QApplication.queryKeyboardModifiers",
                return_value=Qt.ControlModifier), patch.object(ctrl.ring,"popup") as show, patch(
                "su_document_tools.radial.explorer_files",return_value=[]):
            for _ in range(4):
                ctrl.poll()
            show.assert_called_once()

    def test_ecm_requires_single_menu_and_confirmation(self):
        from unittest.mock import MagicMock
        from PySide6.QtWidgets import QMessageBox
        from su_document_tools import ecm
        verb = MagicMock()
        verb.Name = "ECM 올리기 "
        self.assertIsNone(ecm.match_menu([verb,verb]))
        self.assertIsNone(ecm.match_menu([MagicMock(Name="ECM 삭제")]))
        out = self.d/"결과.txt"
        self.w.submit_output(out,"TXT",lambda:out.write_text("example"))
        self.assertTrue(self.wait_until(lambda:all(j.state=="complete" for j in self.w.queue.jobs.values())))
        self.w.refresh_queue()
        self.w.queue_table.selectRow(0)
        self.assertEqual(self.w.selected_output(),out)
        with patch.object(ecm,"registration_menu",return_value=ecm.match_menu([verb])), patch.object(
                QMessageBox,"exec",side_effect=[QMessageBox.No,QMessageBox.Yes]):
            self.w.register_ecm()
            verb.DoIt.assert_not_called()
            self.w.register_ecm()
            verb.DoIt.assert_called_once()

    def test_ecm_from_ring(self):
        file = self.d/"승인 문서.pdf"
        file.touch()
        with patch.object(self.w, "register_path") as register, patch.object(self.w, "show_error") as error:
            self.w.quick_action(7,[file])
            register.assert_called_once_with(file)
            other = self.d/"두 번째.pdf"
            other.touch()
            self.w.quick_action(7,[file,other])
            error.assert_called_once()
            register.assert_called_once()

    def test_companion_reuses_queue_and_reserves_outputs(self):
        import json
        from su_document_tools import explorer
        src = self.d/"한글.txt"
        src.write_text("합계 1,234",encoding="utf-8")
        folder = self.d/"SU 결과"
        payload = json.dumps(["su-txt",[str(src)],["Subfolder",folder.name]])
        with patch.object(Path,"home",return_value=self.d), patch.object(self.w,"save",side_effect=AssertionError):
            server = explorer.activation(payload,companion=True)
            try:
                submit = explorer.listen(server,self.w,companion=True)
                submit(payload)
                self.assertIsNone(explorer.activation(payload,companion=True))
                self.assertTrue(self.wait_until(lambda: (folder/"한글_OCR (2).txt").exists()))
                self.assertEqual(len(self.w.outputs),2)
                self.assertEqual(src.read_text(encoding="utf-8"),"합계 1,234")
                for path in self.w.outputs.values():
                    self.assertIn("합계 1,234",path.read_text(encoding="utf-8-sig"))
            finally:
                server.close()
                server.lock.unlock()

    def test_local_activation_groups_selection(self):
        from su_document_tools import explorer
        with patch.object(Path,"home",return_value=self.d):
            server = explorer.activation("")
            try:
                submit = explorer.listen(server, self.w)
                first, second = self.d/"가 나.txt", self.d/"나.txt"
                first.touch()
                second.touch()
                submit(str(first))
                self.assertIsNone(explorer.activation(str(second)))
                self.assertTrue(self.wait_until(lambda:self.w.desktop.ring.isVisible()))
                self.assertEqual(self.w.sources,[first,second])
                self.w.desktop.ring.hide()
            finally:
                server.close()
                server.lock.unlock()

    def test_toolbar_edits_persist_and_dispatch(self):
        from PySide6.QtCore import QPoint, QModelIndex
        from PIL import Image
        self.w.navigate("Toolbar",False)
        ed = self.w.editor
        QTest.mouseClick(self.w.preview_ring, Qt.LeftButton, pos=QPoint(305,184))
        self.assertEqual(ed.listing.currentRow(),2)
        ed.down.click()
        self.assertEqual(self.w.tasks[3],"search")
        ed.remove.click()
        self.assertNotIn("search",self.w.tasks)
        ed.available.setCurrentIndex(ed.available.findData("png"))
        ed.add.click()
        model = ed.listing.model()
        self.assertTrue(model.moveRow(QModelIndex(),len(self.w.tasks)-1,QModelIndex(),0))
        self.assertEqual(self.w.tasks[0],"png")
        ed.tabs["이미지"].click()
        ed.remove.click()
        saved = list(self.w.tasks)
        self.w.close()
        self.w = Window()
        self.w.show()
        self.assertEqual(self.w.editor.profile,"이미지")
        self.assertEqual(self.w.tasks,saved)
        self.w.editor.tabs["문서"].click()
        self.assertEqual(self.w.tasks[0],"png")
        src = self.d/"source.jpg"
        dst = self.d/"result.png"
        Image.new("RGB",(50,22),"red").save(src)
        self.w.select_files([src])
        ring = self.w.desktop.ring
        ring.popup(QPoint(400,400))
        with patch.object(self.w,"save",return_value=dst):
            QTest.mouseClick(ring, Qt.LeftButton, pos=QPoint(184,60))
        self.assertTrue(self.wait_until(dst.exists))
        with Image.open(dst) as result:
            self.assertEqual(result.format,"PNG")
        self.w.editor.reset.click()
        self.assertEqual(self.w.tasks[0],"txt")
        self.w.editor.tabs["이미지"].click()
        self.assertEqual(self.w.tasks,saved)

    def test_toolbar_limits_geometry_and_invalid_settings(self):
        from math import sin,cos,tau
        from su_document_tools.radial import segment
        from su_document_tools.toolbar import load_tasks,DEFAULTS
        ed = self.w.editor
        for _ in range(12):
            ed.remove.click()
        self.assertEqual(len(self.w.tasks),3)
        for n in range(3,11):
            self.assertEqual(len(self.w.tasks),n)
            for i in range(n):
                angle = tau*i/n
                self.assertEqual(segment(120*sin(angle),-120*cos(angle),n),i)
            ed.add.click()
        self.assertEqual(len(self.w.tasks),10)
        for raw in ("txt,txt,txt","txt,ecm,unknown","txt"):
            ed.settings.setValue("toolbar/문서",raw)
            self.assertEqual(load_tasks(ed.settings,"문서"),list(DEFAULTS["문서"]))

    def test_toolbar_json_extraction(self):
        import json
        ed = self.w.editor
        ed.available.setCurrentIndex(ed.available.findData("json"))
        ed.add.click()
        src = self.d/"sample.txt"
        src.write_text("합계금액 3,265,900",encoding="utf-8")
        dst = self.d/"result.json"
        with patch.object(self.w,"save",return_value=dst):
            self.w.quick_action(self.w.tasks.index("json"),[src])
        self.assertTrue(self.wait_until(dst.exists))
        self.assertEqual(json.loads(dst.read_text(encoding="utf-8"))[0]["text"],"합계금액 3,265,900")

    def test_filee_uses_clicked_file_or_prompts_once(self):
        old, clicked = self.d/"old.pdf", self.d/"문서.pdf"
        for src in (old, clicked):
            src.touch()
        self.w.select_files([old])
        with patch.object(self.w,"pick") as picker, patch.object(self.w,"run_page_ocr") as ocr:
            self.w.handle_filee("su-ocr",[clicked])
            picker.assert_not_called()
            self.assertEqual(self.w.sources,[clicked])
            ocr.assert_called_once()
            self.w.handle_filee("su-ocr",[])
            picker.assert_called_once()
            self.assertFalse(self.w.sources)
            ocr.assert_called_once()
        with patch.object(self.w,"pick",side_effect=lambda:self.w.select_files([clicked])) as picker, patch.object(self.w,"register_path") as register:
            self.w.handle_filee("su-ecm",[])
            picker.assert_called_once()
            register.assert_called_once_with(clicked)

    def test_ocr_preview_uses_background_and_no_json_picker(self):
        from su_document_tools.page_dialog import PageDialog
        from reportlab.pdfgen.canvas import Canvas
        src = self.d/"preview.pdf"
        pdf = Canvas(str(src))
        pdf.drawString(50,700,"Amount 123456")
        pdf.save()
        self.assertTrue(Path(self.w.model).is_file())
        self.assertNotIn("Invoice",self.w.nav_buttons)
        dialog = PageDialog(self.w,src)
        dialog.show()
        try:
            self.assertTrue(self.wait_until(dialog.read.isEnabled))
            dialog.read.click()
            self.assertTrue(self.wait_until(dialog.read.isEnabled))
            self.assertIn("123456",dialog.text.toPlainText())
            self.assertFalse(self.w.queue.jobs)
            dialog.clear()
            self.assertFalse(dialog.text.toPlainText())
        finally:
            dialog.reject()

    def test_pdf_group_actions_keep_source(self):
        src, more = self.d/"first.pdf", self.d/"second.pdf"
        src.touch()
        more.touch()
        with patch.object(self.w,"pick") as picker, patch.object(self.w,"run_split") as split:
            self.w.handle_filee("su-split",[src])
            split.assert_called_once()
            picker.assert_not_called()
            self.assertEqual(self.w.sources,[src])
        with patch("su_document_tools.qt_ui.QFileDialog.getOpenFileNames",return_value=([str(more)],"")), patch.object(self.w,"run_pdf") as merge:
            self.w.handle_filee("su-merge",[src])
            merge.assert_called_once()
            self.assertEqual(self.w.sources,[src,more])

    def test_filee_companion(self):
        self.w.close()
        self.w = Window(companion=True)
        edit=self.w.nav_buttons["Toolbar"]
        self.assertFalse(edit.isHidden())
        self.assertEqual(edit.text(),"도넛 편집")
        with patch("subprocess.Popen") as start:
            edit.click()
            self.assertEqual(start.call_args.args[0][1],"--edit-toolbar")
        src = self.d/"한글 문서.txt"
        src.write_text("합계금액 1,265,900",encoding="utf-8")
        out = self.d/"인식 결과.txt"
        with patch.object(self.w,"save",return_value=out):
            self.w.handle_filee("su-txt",[src])
        self.assertFalse(hasattr(self.w.desktop,"right_click"))
        self.assertTrue(self.wait_until(out.exists))
        self.assertIn("1,265,900",out.read_text(encoding="utf-8-sig"))
        self.assertEqual(self.w.selected_page,"Queue")

if __name__=="__main__":unittest.main()
