"""Region selection and transient OCR results. No screen images are written to disk."""
from PySide6.QtCore import Qt, QRect, QTimer, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QPixmap, QImage
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPlainTextEdit, QLabel, QSplitter)


class Region(QWidget):
    def __init__(self, screen, done):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.done, self.start, self.box = done, None, QRect()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        self.setScreen(screen)
        self.setGeometry(screen.geometry())
        self.display = screen

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(16, 22, 44, 70))
        p.setPen(QPen(QColor("#ffffff"), 2))
        p.drawText(24, 36, "읽을 부분을 드래그하세요    ·    Esc 또는 우클릭으로 취소")
        if self.start is not None:
            p.setCompositionMode(QPainter.CompositionMode_Clear)
            p.fillRect(self.box, Qt.transparent)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            p.drawRect(self.box)
        p.end()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.done(None, None)

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            self.done(None, None)
        elif e.button() == Qt.LeftButton:
            self.start = e.position().toPoint()
            self.box = QRect(self.start, self.start)

    def mouseMoveEvent(self, e):
        if self.start is not None:
            self.box = QRect(self.start, e.position().toPoint()).normalized().intersected(self.rect())
            self.update()

    def mouseReleaseEvent(self, e):
        if self.start is not None and e.button() == Qt.LeftButton:
            self.mouseMoveEvent(e)
            self.done(self.display, self.box)


class Instant(QWidget):
    completed = Signal(int, str, str)

    def __init__(self, owner, preview, button):
        super().__init__()
        self.owner, self.preview = owner, preview
        self.generation, self.overlays, self.job = 0, [], None
        self.status = QLabel("")
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("인식 결과")
        self.editor.setStyleSheet("QPlainTextEdit{padding:12px;border:1px solid #9895ae;border-radius:8px;font-size:15px}")
        self.preview.setMinimumSize(160,160)
        self.preview.reset("선택한 이미지")
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        bar.addWidget(button("영역 캡처", self.capture, True))
        bar.addWidget(button("이미지 붙여넣기 · Ctrl+V", owner.clipboard_ocr))
        bar.addStretch()
        self.copy = button("전체 복사", self.copy_text)
        self.copy.setEnabled(False)
        self.editor.textChanged.connect(lambda: self.copy.setEnabled(bool(self.editor.toPlainText())))
        bar.addWidget(self.copy)
        bar.addWidget(button("지우기", self.clear))
        layout.addLayout(bar)
        split = QSplitter(Qt.Horizontal)
        split.addWidget(preview)
        split.addWidget(self.editor)
        split.setSizes([440,440])
        layout.addWidget(split,1)
        layout.addWidget(self.status)
        self.completed.connect(self.show_result)

    def clear(self):
        self.generation += 1
        if self.job:
            self.owner.queue.cancel_preview(self.job)
        self.preview.reset("선택한 이미지")
        self.editor.clear()
        self.editor.document().clearUndoRedoStacks()
        self.status.setText("")

    def copy_text(self):
        QApplication.clipboard().setText(self.editor.toPlainText())
        self.status.setText("복사됨")

    def capture(self):
        if self.overlays:
            return
        self.owner.hide()
        self.overlays = [Region(screen, self.finish) for screen in QApplication.screens()]
        for overlay in self.overlays:
            overlay.show()
            overlay.raise_()
        if self.overlays:
            self.overlays[0].activateWindow()
        else:
            self.owner.desktop.restore()

    def finish(self, screen, box):
        if not self.overlays:
            return
        for overlay in self.overlays:
            overlay.hide()
            overlay.deleteLater()
        self.overlays = []
        def grab():
            try:
                if screen is None or box.width() < 4 or box.height() < 4:
                    self.status.setText("캡처를 취소했습니다.")
                    return
                image = screen.grabWindow(0, box.x(), box.y(), box.width(), box.height()).toImage()
                self.recognize(image)
            except RuntimeError:
                self.status.setText("화면을 읽지 못했습니다. 연결된 모니터를 확인하세요.")
            finally:
                self.owner.desktop.restore()
        QTimer.singleShot(160, grab)

    def recognize(self, image):
        from .extract import read_screen, ocr_engine
        if image.isNull() or image.width()*image.height() > 60_000_000:
            self.status.setText("이미지를 읽을 수 없습니다. 영역 크기와 화면 보호 설정을 확인하세요.")
            return
        self.clear()
        model, generation = self.owner.model, self.generation
        picture = image.convertToFormat(QImage.Format_RGB32).copy()
        self.preview.set_picture(QPixmap.fromImage(picture))
        self.status.setText("인식 중…")
        def worker():
            try:
                from PIL.ImageQt import fromqimage
                spans = read_screen(fromqimage(picture), ocr_engine(model))
                from .extract import rows
                text = "\n".join(" ".join(s.text for s in line) for line in rows(spans))
                self.completed.emit(generation, text, "" if text else "인식된 글자가 없습니다.")
            except Exception as exc:
                self.completed.emit(generation, "", "인식 실패 · " + str(exc)[:140])
        self.job = self.owner.queue.preview(worker)

    def show_result(self, generation, text, status):
        if generation == self.generation:
            self.editor.setPlainText(text)
            self.status.setText(status)
