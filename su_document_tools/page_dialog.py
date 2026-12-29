"""Select pages and an optional proportional region without blocking the PDF worker."""
from PySide6.QtCore import Qt, QRectF, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QPlainTextEdit, QSpinBox, QVBoxLayout, QWidget)

from .page_export import preview_bytes


class Region(QWidget):
    changed = Signal()
    def __init__(self):
        super().__init__()
        self.picture = QPixmap()
        self.box = self.start = None
        self.setMinimumSize(480,380)
        self.setCursor(Qt.CrossCursor)

    def bounds(self):
        size = self.picture.size().scaled(self.size(), Qt.KeepAspectRatio)
        rect = QRectF(0,0,size.width(),size.height())
        rect.moveCenter(QRectF(self.rect()).center())
        return rect

    def paintEvent(self, event):
        if self.picture.isNull():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = self.bounds()
        p.drawPixmap(r, self.picture, QRectF(self.picture.rect()))
        if self.box:
            x,y,right,bottom = self.box
            p.setPen(QPen(QColor("#6255BE"),2))
            p.setBrush(QColor(99,85,191,45))
            p.drawRect(QRectF(r.left()+x*r.width(),r.top()+y*r.height(),
                              (right-x)*r.width(),(bottom-y)*r.height()))
        p.end()

    def mousePressEvent(self, event):
        if event.button()==Qt.LeftButton and not self.picture.isNull() and self.bounds().contains(event.position()):
            self.changed.emit()
            self.start = event.position()
            self.box = None
            self.update()

    def mouseMoveEvent(self, event):
        if self.start is None:
            return
        r = self.bounds()
        b = QRectF(self.start,event.position()).normalized().intersected(r)
        self.box = None
        if min(b.width(),b.height()) >= 5:
            self.box = ((b.left()-r.left())/r.width(), (b.top()-r.top())/r.height(),
                        (b.right()-r.left())/r.width(), (b.bottom()-r.top())/r.height())
        self.update()

    def mouseReleaseEvent(self, event):
        self.mouseMoveEvent(event)
        self.start = None


class PageDialog(QDialog):
    def __init__(self, host, src):
        super().__init__(host)
        self.src = src
        self.host = host
        self.setWindowTitle("페이지 · 영역 OCR")
        self.resize(910,610)
        self.setStyleSheet("QDialog {background:"+host.theme["bg"]+";}")
        layout = QHBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(18,18,18,18)
        self.canvas = Region()
        self.canvas.setStyleSheet("background:"+host.theme["field"]+";")
        self.canvas.setAttribute(Qt.WA_StyledBackground)
        layout.addWidget(self.canvas,1)
        side = QVBoxLayout()
        side.setSpacing(13)
        side.addWidget(QLabel("페이지 · 영역 OCR",objectName="h2"))
        layout.addLayout(side)
        form = QFormLayout()
        form.setVerticalSpacing(10)
        side.addLayout(form)
        pdf = src.suffix.lower()==".pdf"
        self.page = QSpinBox()
        self.page.setRange(1,1)
        self.page.setEnabled(False)
        form.addRow("미리보기", self.page)
        self.pages = QLineEdit()
        self.pages.setPlaceholderText("비우면 전체 · 예: 1,3-5")
        self.pages.setEnabled(pdf)
        form.addRow("처리 페이지", self.pages)
        here = QPushButton("현재 페이지만 처리")
        here.setEnabled(pdf)
        here.clicked.connect(lambda:self.pages.setText(str(self.page.value())))
        form.addRow(here)
        self.force = QCheckBox("텍스트가 있는 페이지도 OCR")
        self.force.setChecked(host.force_pdf.isChecked())
        self.force.setVisible(pdf)
        form.addRow(self.force)
        self.fmt = QComboBox()
        for name, key in (("Excel","xlsx"),("TXT","txt"),("좌표 JSON","json")):
            self.fmt.addItem(name,key)
        form.addRow("결과",self.fmt)
        self.separate = QCheckBox("페이지마다 별도 파일로 저장")
        self.separate.setEnabled(pdf)
        form.addRow(self.separate)
        hint = QLabel("미리보기에서 드래그하면 선택한 모든 페이지의 같은 비율 영역만 OCR합니다. 영역을 지우면 페이지 전체를 읽습니다. Excel은 원본 페이지별로 시트를 만듭니다.")
        hint.setWordWrap(True)
        hint.setMaximumWidth(310)
        side.addWidget(hint)
        clear = QPushButton("영역 지우기")
        self.reset_region = clear
        clear.clicked.connect(self.clear)
        side.addWidget(clear)
        self.read = QPushButton("현재 페이지 인식 미리보기")
        self.read.clicked.connect(self.recognize)
        side.addWidget(self.read)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setPlaceholderText("원문과 비교할 인식 결과가 여기에 표시됩니다.")
        self.text.setMaximumWidth(310)
        self.text.setMinimumHeight(90)
        side.addWidget(self.text,1)
        self.canvas.changed.connect(self.text.clear)
        self.force.toggled.connect(self.text.clear)
        self.reading = False
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setMaximumWidth(310)
        side.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.go = buttons.button(QDialogButtonBox.Ok)
        self.go.setText("백그라운드로 저장" if host.output_rule else "저장 위치 선택")
        buttons.button(QDialogButtonBox.Cancel).setText("취소")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        side.addWidget(buttons)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.finish_preview)
        self.page.valueChanged.connect(self.load)
        self.load(1)

    def recognize(self):
        from .extract import extract, rows
        src, model, region = self.src, self.host.model, self.canvas.box
        force, number = self.force.isChecked(), self.page.value()
        pages = [number] if src.suffix.lower()==".pdf" else None
        results = []
        def work():
            spans = extract(src, model, force_pdf=force, pages=pages, region=region)
            results.append("\n".join("  ".join(s.text for s in row) for row in rows(spans)))
        self.results = results
        self.reading = True
        self.text.clear()
        for widget in (self.read,self.go,self.page,self.force,self.canvas,self.reset_region):
            widget.setEnabled(False)
        self.status.setText("인식 중…")
        self.job = self.host.queue.preview(work)
        self.timer.start(60)

    def clear(self):
        self.text.clear()
        self.canvas.box = None
        self.canvas.update()

    def load(self, number):
        self.read.setEnabled(False)
        self.text.clear()
        self.page.setEnabled(False)
        self.go.setEnabled(False)
        self.status.setText("대기 중인 변환 후 미리보기를 표시합니다.")
        self.canvas.start = None
        self.canvas.picture = QPixmap()
        self.canvas.update()
        results = []
        src = self.src
        self.results = results
        self.job = self.host.queue.preview(lambda:results.append(preview_bytes(src, number)))
        self.timer.start(60)

    def finish_preview(self):
        if self.job.state in ("queued","running"):
            return
        self.timer.stop()
        if self.reading:
            self.reading = False
            for widget in (self.read,self.go,self.force,self.canvas,self.reset_region):
                widget.setEnabled(True)
            self.page.setEnabled(self.page.maximum()>1)
            self.text.setPlainText(self.results[0] if self.results else "")
            self.status.setText(self.job.detail or "원문과 금액을 대조하세요.")
            return
        if not self.results:
            self.status.setText(self.job.detail or "미리보기가 취소되었습니다.")
            return
        data, count = self.results.pop()
        self.canvas.picture.loadFromData(data)
        self.canvas.update()
        self.page.setMaximum(count)
        self.page.setEnabled(count>1)
        self.go.setEnabled(not self.canvas.picture.isNull())
        self.read.setEnabled(self.go.isEnabled())
        self.status.setText(f"전체 {count}페이지")

    def done(self, result):
        self.timer.stop()
        self.host.queue.cancel_preview(self.job)
        super().done(result)
