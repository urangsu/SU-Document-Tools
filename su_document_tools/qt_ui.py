"""Optional native Qt frontend. All operations use the tested local core."""
from __future__ import annotations
import io, sys, os
from .radial import Desktop, MODS
from PySide6.QtGui import QCursor, QIcon
from pathlib import Path
from queue import Queue, Empty
from collections import Counter
from PySide6.QtCore import Qt, QRectF, QPropertyAnimation, QEasingCurve, Property, QTimer, QSize
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont, QFontDatabase, QLinearGradient, QKeySequence, QShortcut, QPixmap
from PySide6.QtWidgets import (
    QApplication,QMainWindow,QWidget,QFrame,QLabel,QPushButton,QAbstractButton,
    QVBoxLayout,QHBoxLayout,QGridLayout,QStackedWidget,QFileDialog,QMessageBox,QLineEdit,
    QSpinBox,QComboBox,QCheckBox,QTableWidget,QTableWidgetItem,QHeaderView,QProgressBar,
    QGraphicsOpacityEffect,QScrollArea,QTabWidget,QSplitter,QAbstractItemView,QDialog,
    QSizePolicy,QApplication
)
from .safety import ToolError, enable_offline_guard, IMAGE_EXTS, ordinary_pdf
from .convert import image_convert,images_to_pdf,pdf_export,pdf_to_images,parse_pages,open_image
from .archives import create_zip,extract_zip
from .extract import _load_engine,extract,read_scan,ocr_engine,save_text,save_spans
from .workbook import export_workbook
from .invoice import recognize
from .searchable import export_searchable_pdf
from .jobs import JobQueue
from . import ecm, explorer, file_tasks
from .results import next_result
from .symbols import symbol

DARK={"bg":"#141920","side":"#171D25","panel":"#1C242E","card":"#212A35","hover":"#2B3D43","line":"#2C3948","text":"#F1F4F6","muted":"#99A9B8","accent":"#7EE5CA","soft":"#163B38","warning":"#FFC886","field":"#141C25","ink":"#092B25","hero":"#193E3B"}
LIGHT={"bg":"#FFFFFF","side":"#FFFFFF","panel":"#FFFFFF","card":"#FFFFFF","hover":"#EFEDE6","line":"#E7E6E2","text":"#1F1E1D","muted":"#6B6A66","accent":"#5F59A6","soft":"#E8E7F9","warning":"#9C5707","field":"#FAFAFC","ink":"#FFFFFF","hero":"#F3F2FC"}
STATE={"queued":"대기","running":"처리 중","complete":"완료","failed":"확인 필요","cancelled":"취소"}
NAV = [("Home", "홈", "Home"), ("Settings", "일반", "Settings"),
       ("Toolbar", "원형 툴바", "Donut"), ("Convert", "파일 변환", "Tune"),
       ("OCR", "OCR", "Search"), ("Files", "파일 관리", "Folder"),
       ("Queue", "작업 대기열", "Folder")]


def color_mix(a,b,t):
    x,y=QColor(a),QColor(b)
    return QColor.fromRgbF(x.redF()+(y.redF()-x.redF())*t,x.greenF()+(y.greenF()-x.greenF())*t,x.blueF()+(y.blueF()-x.blueF())*t)

def icon(p,kind,c,x,y,size=22):
    p.save();p.translate(x,y);p.scale(size/24,size/24)
    p.setPen(QPen(QColor(c),1.7,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin));p.setBrush(Qt.BrushStyle.NoBrush)
    line=lambda a,b,c,d:p.drawLine(a,b,c,d)
    if kind=="home":
        line(3,11,12,3);line(12,3,21,11);line(6,9,6,21);line(18,9,18,21);line(6,21,10,21);line(14,21,18,21);line(10,21,10,15);line(10,15,14,15);line(14,15,14,21)
    elif kind=="swap":
        line(3,8,20,8);line(16,4,20,8);line(16,12,20,8);line(21,16,4,16);line(8,12,4,16);line(8,20,4,16)
    elif kind in ("scan","ocr"):
        for x0,y0,sx,sy in [(3,3,1,1),(21,3,-1,1),(3,21,1,-1),(21,21,-1,-1)]:
            line(x0,y0,x0+5*sx,y0);line(x0,y0,x0,y0+5*sy)
        line(6,12,18,12);line(8,8,16,8);line(8,16,13,16)
    elif kind=="invoice":
        p.drawRoundedRect(QRectF(5,3,14,18),2,2)
        line(8,8,16,8);line(8,12,16,12);line(8,16,12,16);line(15,16,17,16)
    elif kind=="queue":
        for yy in (6,12,18):p.drawEllipse(QRectF(3,yy-1.5,3,3));line(9,yy,21,yy)
    elif kind=="image":
        p.drawRoundedRect(QRectF(3,4,18,16),2,2);p.drawEllipse(QRectF(6,7,4,4));line(4,18,10,12);line(10,12,14,16);line(14,16,18,11);line(18,11,21,14)
    elif kind=="zip":
        p.drawRoundedRect(QRectF(4,3,16,18),2,2)
        for yy in (6,9,12):line(11,yy,13,yy)
        p.drawRoundedRect(QRectF(10,15,4,4),1,1)
    elif kind=="excel":
        p.drawRoundedRect(QRectF(3,3,18,18),2,2)
        line(3,8,21,8);line(3,13,21,13);line(3,17,21,17);line(9,8,9,21);line(15,8,15,21)
    elif kind=="folder":
        line(3,7,3,20);line(3,20,21,20);line(21,20,21,9);line(21,9,12,9);line(12,9,9,6);line(9,6,3,6)
    elif kind=="check":
        line(5,12,10,17);line(10,17,20,7)
    else:
        p.drawRoundedRect(QRectF(5,3,14,18),2,2);line(8,10,16,10);line(8,14,16,14);line(8,17,13,17)
    p.restore()

class ActionCard(QAbstractButton):
    """Native keyboard-focusable card with smoothly interpolated hover color."""
    def __init__(self, app, ident,title,desc,kind,action):
        super().__init__();self.host=app;self.ident=ident;self.title=title;self.desc=desc;self.kind=kind;self._hover=0.
        self.setObjectName("card_"+ident);self.setAccessibleName(title+" "+desc);self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus);self.setMinimumSize(175,114);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.anim=QPropertyAnimation(self,b"hover");self.anim.setDuration(180);self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.clicked.connect(action)
    def sizeHint(self):return QSize(214,120)
    def get_hover(self):return self._hover
    def set_hover(self,v):self._hover=v;self.update()
    hover=Property(float,get_hover,set_hover)
    def animate(self,val):
        self.anim.stop()
        if not self.host.motion:self.set_hover(val);return
        self.anim.setStartValue(self._hover);self.anim.setEndValue(val);self.anim.start()
    def enterEvent(self,event):self.animate(1.);super().enterEvent(event)
    def leaveEvent(self,event):self.animate(0.);super().leaveEvent(event)
    def focusInEvent(self,event):self.animate(1.);super().focusInEvent(event)
    def focusOutEvent(self,event):self.animate(0.);super().focusOutEvent(event)
    def keyPressEvent(self,event):
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
            self.click();event.accept();return
        super().keyPressEvent(event)
    def paintEvent(self,event):
        theme=self.host.theme;p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(1,1,self.width()-2,self.height()-2)
        t=max(self._hover,0.35 if self.isDown() else 0)
        p.setBrush(color_mix(theme["card"],theme["hover"],t));p.setPen(QPen(QColor(theme["accent"] if self.hasFocus() else theme["line"]),1.1))
        p.drawRoundedRect(rect,13,13)
        if self.height() < 90:
            icon(p,self.kind,theme["accent"],18,21,24)
            p.setPen(QColor(theme["text"]))
            p.setFont(QFont(self.font().family(),11,QFont.DemiBold))
            p.drawText(QRectF(54,0,self.width()-65,66),Qt.AlignVCenter,self.title)
            p.end()
            return
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(theme["soft"]));p.drawRoundedRect(QRectF(16,14,40,36),10,10)
        icon(p,self.kind,theme["accent"],25,20,22)
        p.setPen(QColor(theme["text"]));f=QFont(self.font());f.setPointSize(13);f.setWeight(QFont.Weight.DemiBold);p.setFont(f)
        p.drawText(QRectF(16,55,self.width()-33,27),Qt.AlignmentFlag.AlignVCenter,self.title)
        p.setPen(QColor(theme["muted"]));f.setPointSize(9);f.setWeight(QFont.Weight.Normal);p.setFont(f)
        text=p.fontMetrics().elidedText(self.desc,Qt.TextElideMode.ElideRight,self.width()-34)
        p.drawText(QRectF(16,83,self.width()-33,24),Qt.AlignmentFlag.AlignVCenter,text)
        p.setPen(QPen(QColor(theme["muted"]),1.3));x=self.width()-22;p.drawLine(x-5,26,x,31);p.drawLine(x,31,x-5,36)
        p.end()

class SourcePreview(QLabel):
    """Fit the selected first-page preview without cropping on window resize."""
    def __init__(self,parent=None):
        super().__init__(parent);self.original=QPixmap();self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True);self.setObjectName("muted");self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Ignored)
    def set_picture(self,pixmap):
        self.original=pixmap;self.render_picture()
    def reset(self,text):
        self.original=QPixmap();self.clear();self.setText(text)
    def render_picture(self):
        if not self.original.isNull():
            self.setPixmap(self.original.scaled(max(1,self.width()-12),max(1,self.height()-12),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,event):
        super().resizeEvent(event);self.render_picture()

class DropZone(QFrame):
    def __init__(self,host):
        super().__init__();self.host=host;self.setObjectName("dropZone");self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(222)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(9)
        self.mark = label("", "dropMark")
        self.mark.setAlignment(Qt.AlignCenter)
        self.mark.setFixedSize(56,56)
        layout.addWidget(self.mark, 0, Qt.AlignHCenter)
        layout.addWidget(label("여기에 파일을 놓으세요", "dropTitle"), 0, Qt.AlignHCenter)
        self.detail = label("JPG · PNG · WEBP · PDF · DOCX · TXT · ZIP", "muted")
        self.detail.setMinimumWidth(380)
        self.detail.setWordWrap(True)
        self.detail.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.detail)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and not event.modifiers() and self.rect().contains(event.pos()):
            self.host.pick()

    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if urls and all(x.isLocalFile() for x in urls):
            event.acceptProposedAction();self.setProperty("hovered",True);self.style().unpolish(self);self.style().polish(self)
        else:event.ignore()
    def dragLeaveEvent(self,e):self.setProperty("hovered",False);self.style().unpolish(self);self.style().polish(self);e.accept()
    def dropEvent(self,e):
        self.dragLeaveEvent(e);urls=e.mimeData().urls()
        if urls and all(x.isLocalFile() for x in urls):self.host.select_files([Path(x.toLocalFile()) for x in urls]);e.acceptProposedAction()
        else:e.ignore()

def label(text,ident=None):
    q=QLabel();q.setTextFormat(Qt.TextFormat.PlainText);q.setText(text)
    if ident:q.setObjectName(ident)
    return q

def button(text,func,primary=False):
    b=QPushButton(text);b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setObjectName("primary" if primary else "secondary");b.clicked.connect(func);return b

def panel(ident="panel"):
    x=QFrame();x.setObjectName(ident);return x

def table(headers):
    x=QTableWidget(0,len(headers));x.setHorizontalHeaderLabels(headers)
    x.verticalHeader().hide();x.setAlternatingRowColors(True);x.setShowGrid(False)
    x.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows);x.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    x.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive);x.horizontalHeader().setStretchLastSection(True)
    return x

def fill_table(t,rows):
    t.setRowCount(len(rows))
    for r,values in enumerate(rows):
        for c,v in enumerate(values):
            item=QTableWidgetItem("" if v is None else str(v));t.setItem(r,c,item)
    t.resizeColumnsToContents()
    for c in range(t.columnCount()-1):
        if t.columnWidth(c)>210:t.setColumnWidth(c,210)

class Window(QMainWindow):
    def __init__(self, companion=False):
        self.companion = companion
        super().__init__();self.theme=LIGHT;self.motion=True;self.sources=[];self.model=None;self.font_path=None
        self.queue=JobQueue(on_idle=_load_engine.cache_clear);self.review_events=Queue();self.current_review=None;self.selected_page="Home";self.anim=None
        self.setWindowTitle("SU Docs · OCR" if companion else "SU Docs");self.setMinimumSize(1040,710);self.resize(1100,790)
        core=QWidget();core.setObjectName("root");self.setCentralWidget(core)
        shell=QHBoxLayout(core);shell.setContentsMargins(0,0,0,0);shell.setSpacing(0)
        side=QFrame();side.setObjectName("sidebar");side.setFixedWidth(234);shell.addWidget(side)
        sl=QVBoxLayout(side);sl.setContentsMargins(14,22,14,20);sl.setSpacing(2)
        mark = QHBoxLayout()
        mark.setContentsMargins(9,0,0,0)
        self.logo = label("")
        mark.addWidget(self.logo)
        brand = QVBoxLayout()
        brand.setSpacing(2)
        brand.addWidget(label("SU Document Tools","brand"))
        mark.addLayout(brand,1)
        sl.addLayout(mark)
        sl.addSpacing(21)
        self.nav_buttons={}
        for name,korean,kind in NAV:
            b=QPushButton(korean);b.setObjectName("nav");b.setCheckable(True);b.setAccessibleName(name+" "+korean);b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setMinimumHeight(41);b.clicked.connect(lambda checked=False,n=name:self.navigate(n));self.nav_buttons[name]=b;sl.addWidget(b)
        sl.addStretch()
        self.mouse_combo = QComboBox()
        self.theme_button = button("다크 모드",self.toggle_theme)
        self.motion_button = button("모션 끄기",self.toggle_motion)
        sl.addWidget(button("백그라운드로", self.background))
        right=QWidget();right.setObjectName("right");shell.addWidget(right,1)
        rl=QVBoxLayout(right);rl.setContentsMargins(30,21,30,20);rl.setSpacing(14)
        self.toolbar = QWidget()
        top = QHBoxLayout(self.toolbar)
        top.setContentsMargins(0,0,0,0)
        self.count = label("선택 없음","badge")
        top.addWidget(self.count)
        top.addStretch()
        if not companion:top.addWidget(button("원형 툴바",lambda:self.desktop.ring.popup(QCursor.pos())))
        top.addWidget(button("빠른 작업",self.open_palette))
        top.addWidget(button("파일 추가",self.pick,True))
        rl.addWidget(self.toolbar)
        self.stack=QStackedWidget();rl.addWidget(self.stack,1)
        self.pages={};builders={"Home":self.build_home,"Files":lambda:file_tasks.page(self,button),"Settings":self.build_settings,"Toolbar":self.build_toolbar,"Convert":self.build_convert,"OCR":self.build_ocr,"Invoice":self.build_invoice,"Queue":self.build_queue}
        for name,fn in builders.items():
            page=fn();self.pages[name]=page;self.stack.addWidget(page)
        self.footer=label("준비됨","small");rl.addWidget(self.footer)
        self.timer=QTimer(self);self.timer.setInterval(80);self.timer.timeout.connect(self.poll);self.timer.start()
        shortcut=QShortcut(QKeySequence("Ctrl+O"),self);shortcut.activated.connect(self.pick)
        qs=QShortcut(QKeySequence("Ctrl+K"),self);qs.activated.connect(self.open_palette)
        self.desktop = Desktop(self, icon, self.mouse_combo)
        if companion:
            self.nav_buttons["Toolbar"].setText("도넛 편집")
            self.nav_buttons["Toolbar"].setAccessibleName("도넛 편집")
            self.nav_buttons["Toolbar"].setCheckable(False)
            self.toolbar.hide()
            self.shell_checkbox.setText("탐색기 추가 옵션에 SU Docs 등록")
            self.shell_checkbox.setEnabled(sys.platform=="win32")
        self.mouse_combo.currentIndexChanged.connect(self.update_hint)
        self.mouse_combo.currentIndexChanged.connect(self.shortcut_status_update)
        self.shortcut_status_update()
        self.update_hint()
        self.outputs = {}
        self.output_rule = None
        for key, widget in (("model", self.model_label), ("font_path", self.font_label)):
            path = self.desktop.settings.value(key, "")
            if path and Path(path).is_file():
                setattr(self, key, path)
                widget.setText(Path(path).name)
        assets = Path(__file__).resolve().parents[1] / "native" / "ocr"
        if (assets / "model.json").is_file():
            self.model = str(assets / "model.json")
            self.model_label.hide()
        if not self.font_path:
            windows_font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "malgun.ttf"
            for font in (windows_font, assets / "NanumGothic-Regular.ttf"):
                if font.is_file():
                    self.font_path = str(font)
                    self.font_label.setText("맑은 고딕" if font == windows_font else font.stem)
                    break
        self.font_label.setToolTip("검색 PDF 글꼴")
        paste = QShortcut(QKeySequence.Paste, self)
        paste.activated.connect(self.clipboard_ocr)
        self.apply_theme();self.navigate("Home",False)
    def background(self):
        if self.desktop.tray:
            self.hide()
        else:
            self.showMinimized()

    def mousePressEvent(self, event):
        index = self.mouse_combo.currentIndex()
        button = Qt.RightButton if index==0 else Qt.LeftButton
        if (not self.companion and sys.platform != "win32" and event.button() == button
                and index < len(MODS) and event.modifiers() == MODS[index]):
            self.desktop.ring.popup(event.globalPosition().toPoint())
            return
        super().mousePressEvent(event)

    def replace_files(self, paths):
        self.sources = []
        self.count.setText("선택 없음")
        self.update_hint()
        self.convert_selected.setText("선택 없음")
        if paths:
            self.select_files(paths)

    def quick_action(self, index, paths=None):
        key = self.tasks[index]
        if key == "paste":
            self.desktop.restore()
            self.clipboard_ocr()
            return
        if paths is not None:
            self.replace_files(paths)
            if not self.sources:
                return
        if not self.sources:
            self.pick()
            if not self.sources:
                return
        if key == "ecm":
            if len(self.sources) != 1:
                self.show_error("ECM 등록은 파일 한 개를 선택하세요.")
                return
            self.register_path(self.sources[0].absolute())
            return
        if key == "invoice":
            self.desktop.restore()
            self.navigate("Invoice")
        if key in ("txt", "xlsx", "json"):
            self.run_extract(key)
        elif key in ("webp", "jpg", "png"):
            self.run_images(key)
        else:
            actions = {"split": self.run_split, "pages": self.run_page_ocr,
                       "search": self.run_searchable, "invoice": self.run_invoice,
                       "merge": self.run_pdf, "zip": self.run_zip, "edit": self.run_pdf_edit,
                       "render": self.run_pdf_images, "docx": lambda:self.run_extract("txt",True)}
            actions[key]()

    def page(self):
        w=QWidget();v=QVBoxLayout(w);v.setContentsMargins(0,0,0,0);v.setSpacing(14);return w,v
    def heading(self,v,title,subtitle):
        q=label(title,"h1");q.setToolTip(subtitle);v.addWidget(q)
    def cards(self,layout,specs,cols=3):
        g=QGridLayout();g.setSpacing(10)
        for i,s in enumerate(specs):g.addWidget(ActionCard(self,*s),i//cols,i%cols)
        for i in range(cols):g.setColumnStretch(i,1)
        layout.addLayout(g)
    def build_settings(self):
        w,v = self.page()
        v.addWidget(label("일반","h1"))
        v.addWidget(label("Windows 탐색기","h2"))
        self.shell_checkbox = QCheckBox("추가 옵션 표시에 ‘SU Document Tools로 변환’ 추가")
        self.shell_checkbox.setEnabled(sys.platform == "win32")
        try:
            self.shell_checkbox.setChecked(explorer.enabled())
        except OSError as error:
            self.shell_checkbox.setToolTip(str(error))
        self.shell_checkbox.clicked.connect(self.change_shell)
        v.addWidget(self.shell_checkbox)
        note = label("현재 Windows 사용자에게만 적용합니다. 파일을 우클릭하면 원형 툴바를 열 수 있습니다.","muted")
        note.setWordWrap(True)
        v.addWidget(note)
        v.addSpacing(16)
        v.addWidget(label("화면","h2"))
        row = QHBoxLayout()
        row.addWidget(self.theme_button)
        row.addWidget(self.motion_button)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        return w

    def change_shell(self, checked):
        try:
            explorer.configure(checked)
            self.shell_checkbox.setChecked(explorer.enabled())
        except OSError as error:
            self.shell_checkbox.setChecked(not checked)
            self.show_error(error)

    def build_toolbar(self):
        w,v = self.page()
        v.addWidget(label("원형 툴바","h1"))
        row = QHBoxLayout()
        row.addWidget(label("마우스 단축키","h2"))
        row.addStretch()
        row.addWidget(self.mouse_combo)
        v.addLayout(row)
        from .radial import Ring
        from .toolbar import ToolbarEditor
        self.shortcut_status = label("", "muted")
        v.addWidget(self.shortcut_status)
        v.addWidget(label("툴바에서 칸을 선택하고 목록을 드래그해 순서를 바꾸세요. 선택한 구성이 바로 적용됩니다.","muted"))
        self.preview_ring = Ring(self, icon, preview=True)
        self.editor = ToolbarEditor(self, self.preview_ring)
        body = QHBoxLayout()
        body.setSpacing(20)
        left = QVBoxLayout()
        left.addStretch()
        left.addWidget(self.preview_ring,0,Qt.AlignCenter)
        left.addWidget(button("실제 툴바 열기",lambda:self.desktop.ring.popup(QCursor.pos())),0,Qt.AlignCenter)
        left.addStretch()
        body.addLayout(left)
        body.addWidget(self.editor,1)
        v.addLayout(body,1)
        return w

    def shortcut_status_update(self, *args):
        if self.companion:
            text = "SU Docs에서 단축키를 관리합니다."
        elif sys.platform != "win32":
            text = "Windows 외 환경에서는 앱 안에서만 작동합니다."
        elif self.mouse_combo.currentIndex() == 0:
            text = "Windows 등록 성공" if self.desktop.right_click.handle else "등록 실패"
        elif self.desktop.timer.isActive():
            text = "왼쪽 클릭 감지 대기"
        else:
            text = "단축키 꺼짐"
        self.shortcut_status.setText(text+"  ·  감지 "+str(self.desktop.detected)+"회")

    def handle_filee(self, task, paths):
        quiet = bool(paths and self.output_rule and self.desktop.tray
                     and task in ("su-txt","su-excel","su-search") and not self.isVisible())
        if task in ("su-instant","su-paste","su-workspace"):
            self.navigate("OCR",False)
            self.ocr_tabs.setCurrentIndex(0)
            if task == "su-instant":
                self.instant.capture()
            else:
                self.desktop.restore()
                if task == "su-paste":
                    self.clipboard_ocr()
            return
        if not quiet:
            self.desktop.restore()
        self.ocr_tabs.setCurrentIndex(1)
        if task == "su-files":
            self.replace_files(paths)
            self.navigate("Files",False)
            return
        if task == "su-home":
            self.navigate("OCR",False)
            self.replace_files(paths)
            return
        actions = {"su-merge":self.merge_from_click, "su-render":self.run_pdf_images,
                   "su-split":self.run_split, "su-edit":self.run_pdf_edit,
                   "su-invoice":self.run_invoice, "su-search":self.run_searchable}
        if task not in actions and task not in ("su-ocr","su-txt","su-excel","su-ecm"):
            self.show_error("지원하지 않는 작업입니다.")
            return
        self.replace_files(paths)
        if not paths:
            self.pick()
        if not self.sources or (paths and len(self.sources)!=len(paths)):
            return
        self.navigate("OCR",False)
        if task in actions:
            actions[task]()
            if task == "su-invoice":
                return
        elif task == "su-ocr":
            self.run_page_ocr()
        elif task == "su-ecm":
            if len(self.sources) != 1:
                self.show_error("ECM 등록은 한 파일씩 실행하세요.")
                return
            self.register_path(self.sources[0].absolute())
        else:
            self.run_extract("xlsx" if task=="su-excel" else "txt")
        if self.queue.jobs:
            self.navigate("Queue",False)

    def update_hint(self):
        self.quick_panel.setVisible(bool(self.sources))
        if not self.sources:
            hint = "클릭해서 파일을 선택하거나 Ctrl + O를 누르세요."
            if not self.companion and sys.platform == "win32" and self.mouse_combo.currentIndex() < len(MODS):
                hint = f"또는 탐색기에서 {self.mouse_combo.currentText()}으로 원형 툴바를 여세요."
            self.drop.detail.setText(hint)

    def build_home(self):
        w,v=self.page()
        v.addWidget(label("홈","h1"))
        v.addSpacing(1)
        self.drop = DropZone(self)
        v.addWidget(self.drop)
        v.addSpacing(9)
        self.quick_panel = QWidget()
        actions = [
            ("ocr","텍스트 추출","TXT · PDF, 이미지, 문서","ocr",lambda:self.run_extract("txt")),
            ("excel","Excel","표와 인식값 검토","excel",lambda:self.run_extract("xlsx")),
            ("searchable","검색 PDF","스캔 문서를 검색 가능하게","pdf",self.run_searchable),
            ("pdf","PDF 병합","이미지 또는 PDF 묶기","pdf",self.run_pdf),
            ("webp","WEBP","이미지 변환","image",lambda:self.run_images("webp")),
            ("zip","ZIP","압축 및 해제","zip",self.run_zip),
        ]
        grid = QGridLayout()
        grid.setSpacing(10)
        for i, spec in enumerate(actions):
            card = ActionCard(self,*spec)
            card.setFixedHeight(66)
            card.setToolTip(card.desc)
            grid.addWidget(card,i//3,i%3)
        self.quick_panel.setLayout(grid)
        v.addWidget(self.quick_panel)
        bottom=QHBoxLayout()
        bottom.addWidget(label("최근 변환","h2"),1)
        self.all_jobs = button("전체 보기",lambda:self.navigate("Queue"))
        self.all_jobs.hide()
        bottom.addWidget(self.all_jobs)
        v.addLayout(bottom)
        self.home_status=label("변환한 파일이 여기에 표시됩니다.","muted")
        v.addWidget(self.home_status)
        self.recent = [label("", "recent") for _ in range(3)]
        for line in self.recent:
            line.setTextFormat(Qt.PlainText)
            v.addWidget(line)
            line.hide()
        v.addStretch()
        return w
    def build_convert(self):
        w,v=self.page();self.heading(v,"변환 도구","필요한 포맷을 선택하고 새 출력 위치를 지정하세요.")
        setting=panel();h=QHBoxLayout(setting);h.setContentsMargins(16,12,16,12);h.setSpacing(9)
        h.addWidget(label("이미지 품질","muted"));self.quality=QSpinBox();self.quality.setRange(1,100);self.quality.setValue(90);self.quality.setSuffix("%");h.addWidget(self.quality)
        h.addWidget(label("최대 가로","muted"));self.max_width=QSpinBox();self.max_width.setRange(0,12000);self.max_width.setSpecialValueText("원본");self.max_width.setSuffix(" px");h.addWidget(self.max_width)
        h.addWidget(label("최대 세로","muted"));self.max_height=QSpinBox();self.max_height.setRange(0,12000);self.max_height.setSpecialValueText("원본");self.max_height.setSuffix(" px");h.addWidget(self.max_height);h.addStretch();v.addWidget(setting)
        h.addWidget(button("PDF 분리",self.run_split,True))
        self.cards(v,[
            ("cvwebp","WEBP","이미지 용량 최적화","image",lambda:self.run_images("webp")),
            ("cvjpg","JPG","호환 이미지","image",lambda:self.run_images("jpg")),
            ("cvpng","PNG","투명도 보존","image",lambda:self.run_images("png")),
            ("cvpdf","PDF 만들기","이미지 묶음 · PDF 병합","pdf",self.run_pdf),
            ("editpdf","PDF 편집","페이지 선택 · 회전 · 압축","pdf",self.run_pdf_edit),
            ("pdfimg","PDF → 이미지","페이지별 PNG/JPG/WEBP","image",self.run_pdf_images),
            ("cvzip","ZIP 압축","여러 파일 묶기","zip",self.run_zip_create),
            ("cvunzip","ZIP 해제","새 폴더에 안전하게 해제","zip",self.run_unzip),
            ("docx","DOCX → TXT","문단·표 논리 구조 추출","pdf",lambda:self.run_extract("txt",True))
        ])
        self.convert_selected=label("선택된 파일 없음","muted");v.addWidget(self.convert_selected);v.addStretch();return w
    def build_ocr(self):
        from .instant import Instant
        self.ocr_tabs = QTabWidget()
        self.instant = Instant(self,SourcePreview(),button)
        self.ocr_tabs.addTab(self.instant,"즉석 OCR")
        self.ocr_tabs.addTab(self.build_document_ocr(),"문서 OCR")
        self.ocr_tabs.currentChanged.connect(lambda _: self.toolbar.setVisible(
            self.selected_page=="OCR" and self.ocr_tabs.currentIndex()==1))
        return self.ocr_tabs

    def build_document_ocr(self):
        w,v=self.page()
        local=panel();l=QVBoxLayout(local);l.setContentsMargins(18,16,18,16);l.setSpacing(9)
        self.model_label=label("OCR 모델 없음","muted");l.addWidget(self.model_label)
        self.font_label=label("미지정","muted")
        self.force_pdf = QCheckBox("PDF 전체 다시 인식")
        self.force_pdf.setToolTip("텍스트가 있는 페이지도 이미지로 읽습니다.")
        options = QHBoxLayout()
        options.addWidget(self.force_pdf,1)
        options.addWidget(self.font_label)
        options.addWidget(button("PDF 글꼴",self.choose_font))
        options.addWidget(button("이미지 붙여넣기",self.clipboard_ocr))
        options.addWidget(button("전체 · 부분 OCR",self.run_page_ocr,True))
        l.addLayout(options)
        v.addWidget(local);self.cards(v,[
            ("txt","TXT","읽기 순서 · 페이지 구분","ocr",lambda:self.run_extract("txt")),
            ("json","좌표 JSON","원본 텍스트·상자·신뢰도","ocr",lambda:self.run_extract("json")),
            ("xlsx","Excel","페이지별 행·열 · 검토","excel",lambda:self.run_extract("xlsx")),
            ("search","검색 PDF","보이지 않는 OCR 텍스트층","pdf",self.run_searchable),
            ("review","세금계산서","후보값 · 금액 검산","invoice",self.run_invoice),
            ("docxtxt","DOCX 텍스트","서식 복원이 아닌 내용 추출","pdf",lambda:self.run_extract("txt",True))
        ])
        note=label("저장 전 금액과 사업자번호를 확인하세요.","muted");note.setWordWrap(True);v.addWidget(note);v.addStretch();return w
    def build_invoice(self):
        w,v=self.page();self.heading(v,"세금계산서 검토","후보값, 원본 좌표, 금액 검산 결과를 확인하세요. 자동 전표처리하지 않습니다.")
        actions=QHBoxLayout();actions.addWidget(button("문서 OCR로 돌아가기",lambda:self.navigate("OCR")));self.review_status=label("검토할 문서를 선택하세요.","badge");actions.addWidget(self.review_status,1)
        actions.addWidget(button("후보 분석",self.run_invoice,True));self.export_review_button=button("Excel 내보내기",self.export_review);self.export_review_button.setEnabled(False);actions.addWidget(self.export_review_button);v.addLayout(actions)
        split=QSplitter(Qt.Orientation.Horizontal)
        source=panel();s=QVBoxLayout(source);s.setContentsMargins(14,14,14,14);s.addWidget(label("원본 · 추출 위치","h2"))
        tabs=QTabWidget();self.source_tabs=tabs;self.source_table=table(["페이지","인식값","좌표","방식","재인식 전 값"]);tabs.addTab(self.source_table,"텍스트 / 좌표")
        self.preview=SourcePreview();self.preview.reset("미리보기가 없습니다.");tabs.addTab(self.preview,"원본 미리보기");s.addWidget(tabs,1);split.addWidget(source)
        results=panel();r=QVBoxLayout(results);r.setContentsMargins(14,14,14,14);r.addWidget(label("인식 후보 · 정합성","h2"));tabs=QTabWidget();self.result_tabs=tabs
        self.field_table=table(["필드","후보값","신뢰도","페이지"]);tabs.addTab(self.field_table,"후보값")
        self.review_table=table(["항목","확인 필요 사유"]);tabs.addTab(self.review_table,"검산 / 검토")
        self.items_table=table(["품목","수량","단가","공급가액","세액"]);tabs.addTab(self.items_table,"품목")
        r.addWidget(tabs,1);split.addWidget(results);split.setStretchFactor(0,1);split.setStretchFactor(1,1);v.addWidget(split,1)
        return w
    def build_queue(self):
        w,v=self.page();self.heading(v,"작업 대기열","진행 중인 작업과 결과를 한눈에. 대기 작업을 선택해 취소할 수 있습니다.")
        h=QHBoxLayout();self.queue_summary=label("작업 0건","badge");h.addWidget(self.queue_summary,1);h.addWidget(button("결과 폴더",self.reveal_output));h.addWidget(button("ECM 등록…",self.register_ecm,True));h.addWidget(button("대기 작업 취소",self.cancel_selected));v.addLayout(h)
        self.progress=QProgressBar();self.progress.setRange(0,100);self.progress.setValue(0);self.progress.setTextVisible(False);v.addWidget(self.progress)
        self.queue_table=table(["작업","상태","상세"]);self.queue_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);v.addWidget(self.queue_table,1)
        n=label("대기 중인 작업만 취소할 수 있습니다.","muted");n.setWordWrap(True);v.addWidget(n)
        return w
    def open_donut_editor(self):
        import subprocess
        root=Path(__file__).resolve().parents[1]
        if not (root/"SU-Docs.exe").is_file():
            root=root/"build"/"SU-Docs-1.0-RC"
        env=os.environ.copy()
        for key in ("DOTNET_ROOT","DOTNET_ROOT_X64"):
            env[key]=str(root/"dotnet")
        try:
            subprocess.Popen([str(root/"SU-Docs.exe"),"--edit-toolbar"],cwd=root,env=env)
        except OSError:
            self.show_error("SU-Docs.exe를 열 수 없습니다. 실행 폴더를 확인하세요.")

    def navigate(self,name,animate=True):
        if self.companion and name=="Toolbar":
            self.open_donut_editor()
            return
        if name not in self.pages:return
        self.selected_page=name
        if self.anim is not None:self.anim.stop()
        for n,b in self.nav_buttons.items():b.setChecked(n==("OCR" if name=="Invoice" else name))
        self.toolbar.setVisible(name in ("Convert","Invoice") or (name=="OCR" and self.ocr_tabs.currentIndex()==1))
        self.footer.setVisible(name not in ("Home","Toolbar"))
        self.update_symbols()
        cur=self.stack.currentWidget()
        if cur is not None:cur.setGraphicsEffect(None)
        page=self.pages[name];self.stack.setCurrentWidget(page)
        if name=="Queue":self.refresh_queue()
        if name=="Files":self.refresh_files()
        if animate and self.motion:
            effect=QGraphicsOpacityEffect(page);effect.setOpacity(0.32);page.setGraphicsEffect(effect)
            self.anim=QPropertyAnimation(effect,b"opacity",self);self.anim.setDuration(210);self.anim.setStartValue(.32);self.anim.setEndValue(1.0);self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self.anim.start()
    def apply_theme(self):
        t=self.theme;self.setStyleSheet("""
QWidget { color: %(text)s; background: transparent; }
QMainWindow, #root, #right { background: %(bg)s; }
#sidebar, #panel, #statusCard { background: %(side)s; border-radius: 14px; }
#sidebar { border-radius: 0; border-right: 1px solid %(line)s; }
#panel, #statusCard { background: %(panel)s; border: 1px solid %(line)s; border-radius: 13px; }
#logo { background: %(accent)s; color: %(ink)s; border-radius: 13px; font-size: 17px; font-weight: 750; }
#brand { font-size: 16px; font-weight: 700; letter-spacing: 0px; }
#h1 { font-size: 25px; font-weight: 750; }
#h2 { font-size: 18px; font-weight: 650; }
#hero { background: %(hero)s; border: 1px solid %(line)s; border-radius: 14px; }
#heroTitle { font-size: 23px; font-weight: 700; }
#eyebrow { color: %(muted)s; font-weight: 650; font-size: 10px; padding: 2px 2px; }
#muted, #small { color: %(muted)s; }
#small { font-size: 10px; }
#accent { color: %(accent)s; font-size: 11px; font-weight: 650; }
#badge { color: %(accent)s; background: %(soft)s; border-radius: 9px; padding: 7px 11px; font-weight: 650; }
QPushButton { border: 1px solid %(line)s; border-radius: 9px; font-weight: 600; padding: 10px 14px; color: %(text)s; background: %(panel)s; }
QPushButton:hover { background: %(hover)s; border-color: %(accent)s; }
QPushButton:focus { border: 2px solid %(accent)s; }
QPushButton:disabled { color: %(muted)s; background: %(field)s; border-color: %(line)s; }
QPushButton#primary { color: %(ink)s; background: %(accent)s; border: 1px solid %(accent)s; }
QPushButton#primary:hover { background: %(accent)s; }
QCheckBox { spacing: 8px; padding: 3px 0; }
QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid %(muted)s; border-radius: 4px; background: %(panel)s; }
QCheckBox::indicator:checked { background: %(accent)s; border: 2px solid %(soft)s; }
QPushButton#setting { padding: 9px 4px; }
QPushButton#nav { text-align: left; padding: 7px 12px; color: %(text)s; border: 1px solid transparent; background: transparent; }
QListWidget { border: 1px solid %(line)s; border-radius: 12px; padding: 6px; background: %(panel)s; outline: 0; }
QListWidget::item { padding: 8px 12px; border-radius: 7px; }
QListWidget::item:selected, QPushButton:checked, QPushButton#nav:checked { background: %(soft)s; color: %(accent)s; border-color: transparent; }
QPushButton#nav:hover { background: %(hover)s; color: %(text)s; }
#dropZone { border: 2px solid %(soft)s; border-radius: 20px; background: %(hero)s; }
#dropZone[hovered="true"] { border: 2px dashed %(accent)s; background: %(soft)s; }
#dropMark { color: %(accent)s; background: %(soft)s; border-radius: 28px; font-size: 31px; }
#dropTitle { font-size: 17px; font-weight: 600; }
QSpinBox, QLineEdit, QComboBox { color: %(text)s; background: %(field)s; padding: 8px; border: 1px solid %(line)s; border-radius: 7px; min-width: 72px; }
QSpinBox:focus,QLineEdit:focus,QComboBox:focus { border-color: %(accent)s; }
QTableWidget { background: %(field)s; alternate-background-color: %(panel)s; border: 1px solid %(line)s; border-radius: 7px; selection-background-color: %(soft)s; selection-color: %(text)s; font-size: 12px; }
QHeaderView::section { background: %(panel)s; color: %(muted)s; padding: 9px; border: 0; font-weight: 650; }
QTabWidget::pane { border: 1px solid %(line)s; border-radius: 8px; }
QTabBar::tab { background: %(panel)s; color: %(muted)s; padding: 10px 13px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { color: %(accent)s; background: %(soft)s; }
QProgressBar { background: %(field)s; border: 1px solid %(line)s; border-radius: 5px; min-height: 9px; max-height: 9px; }
QProgressBar::chunk { background: %(accent)s; border-radius: 5px; }
QSplitter::handle { background: %(bg)s; }
QScrollBar:vertical { background: %(field)s; width: 9px; }
QScrollBar::handle:vertical { background: %(line)s; border-radius: 4px; min-height: 25px; }
"""%t)
        self.theme_button.setText("다크 모드" if t is LIGHT else "라이트 모드")
        self.update_symbols()
        for card in self.findChildren(ActionCard):card.update()
        self.preview_ring.update()

    def update_symbols(self):
        t = self.theme
        self.logo.setPixmap(symbol("Donut","#7F77DD",34))
        self.drop.mark.setPixmap(symbol("Upload",t["accent"],32))
        for name, _, kind in NAV:
            color = t["accent"] if name == self.selected_page else t["text"]
            self.nav_buttons[name].setIcon(QIcon(symbol(kind,color)))
            self.nav_buttons[name].setIconSize(QSize(19,19))

    def open_palette(self):
        # In-app shortcut only. No global input hooks, background capture or browser downloads.
        dlg=QDialog(self);dlg.setObjectName("quickPalette");dlg.setWindowTitle("SU · 빠른 작업")
        dlg.setModal(False);dlg.resize(760,360)
        dlg.setStyleSheet(self.styleSheet()+"QDialog#quickPalette { background: "+self.theme["bg"]+"; }")
        root=QVBoxLayout(dlg);root.setContentsMargins(20,18,20,18);root.setSpacing(12)
        root.addWidget(label("빠른 작업","h1"));root.addWidget(label("Ctrl + K · Tab으로 선택, Enter로 실행 · ESC 닫기","muted"))
        actions=[("p_webp","WEBP","이미지 최적화","image",lambda:self.run_images("webp")),
                 ("p_pdf","PDF","이미지/PDF 묶음","pdf",self.run_pdf),
                 ("p_jpg","JPG","사진 변환","image",lambda:self.run_images("jpg")),
                 ("p_png","PNG","투명 이미지","image",lambda:self.run_images("png")),
                 ("p_ocr","OCR · TXT","텍스트 추출","ocr",lambda:self.run_extract("txt")),
                 ("p_zip","ZIP","파일 묶기 / 해제","zip",self.run_zip)]
        def launch(action):
            dlg.accept();action()
        g=QGridLayout();g.setSpacing(10)
        for i,(ident,title,desc,kind,action) in enumerate(actions):
            card=ActionCard(self,ident,title,desc,kind,lambda checked=False,a=action:launch(a));g.addWidget(card,i//3,i%3)
            if i==0:first=card
        root.addLayout(g);root.addStretch()
        center=self.geometry().center();dlg.move(center.x()-dlg.width()//2,center.y()-dlg.height()//2)
        dlg.show();first.setFocus();self.palette=dlg
        if self.motion:
            eff=QGraphicsOpacityEffect(dlg);eff.setOpacity(.35);dlg.setGraphicsEffect(eff)
            anim=QPropertyAnimation(eff,b"opacity",dlg);anim.setDuration(180);anim.setStartValue(.35);anim.setEndValue(1);anim.setEasingCurve(QEasingCurve.Type.OutCubic);anim.start();dlg._anim=anim
    def toggle_theme(self):
        self.theme=LIGHT if self.theme is DARK else DARK;self.apply_theme()
    def toggle_motion(self):
        self.motion=not self.motion;self.motion_button.setText("모션 끄기" if self.motion else "모션 켜기")
    def show_error(self,e):
        self.footer.setText("작업 전 확인 필요 · "+str(e));QMessageBox.warning(self,"확인 필요",str(e))
    def safety_call(self,fn):
        try:fn()
        except (ToolError,OSError,ValueError) as e:self.show_error(e)
    def pick(self):
        paths,_=QFileDialog.getOpenFileNames(self,"승인된 파일 선택","","업무 파일 (*.jpg *.jpeg *.png *.webp *.tif *.tiff *.bmp *.pdf *.docx *.txt *.zip *.xls *.xlsx *.xlsm *.csv *.tsv *.ppt *.pptx *.doc *.hwp *.hwpx *.json *.xml *.py *.md *.html *.htm *.heic *.7z *.rar);;모든 파일 (*)")
        if paths:self.select_files(paths)
    def select_files(self,paths):
        valid=[];unsupported=[]
        allowed=IMAGE_EXTS|set(".pdf .docx .txt .zip .xls .xlsx .xlsm .csv .tsv .ppt .pptx .doc .hwp .hwpx .json .xml .py .md .html .htm .heic .7z .rar".split())
        for x in paths:
            p=Path(x)
            if p.is_symlink() or not p.is_file() or p.suffix.lower() not in allowed:unsupported.append(p.name);continue
            if p not in valid:valid.append(p)
        if unsupported:
            self.show_error("지원하지 않는 입력: "+", ".join(unsupported[:3]))
        if valid:
            self.sources=valid;self.refresh_files();self.update_hint();self.count.setText(f"{len(valid)}개 선택")
            info=", ".join(p.name for p in valid[:3])+(f" 외 {len(valid)-3}개" if len(valid)>3 else "")
            self.drop.detail.setText(info);self.convert_selected.setText("선택 · "+info);self.footer.setText(f"{len(valid)}개 파일 선택됨")
    def require(self,one=False,allowed=None):
        if not self.sources:self.pick()
        if not self.sources or (one and len(self.sources)!=1):raise ToolError("파일을 하나 선택하세요." if one else "파일을 선택하세요.")
        if allowed and any(p.suffix.lower() not in allowed for p in self.sources):raise ToolError("선택한 파일에서 실행할 수 없는 변환입니다.")
        return list(self.sources)
    def choose_font(self):
        name,_=QFileDialog.getOpenFileName(self,"승인된 TrueType 글꼴","","TrueType (*.ttf)")
        if name:self.desktop.settings.setValue("font_path",name);self.font_path=name;self.font_label.setText(Path(name).name)
    def save(self,ext,hint="result"):
        path,_=QFileDialog.getSaveFileName(self,"결과 파일 저장 · "+hint+ext,hint+ext,ext.upper()+" (*"+ext+")")
        if not path:return None
        p=Path(path)
        if p.suffix.lower()!=ext:return p.with_suffix(ext)
        return p
    def auto_result(self,src,suffix,extension):
        pending = {p for key,p in self.outputs.items() if self.queue.jobs[key].state in ("queued","running")}
        return next_result(src,self.output_rule,suffix,extension,pending)

    def submit_output(self,path,title,action):
        key = self.submit(title, action)
        self.outputs[key] = path

    def submit(self,title,action):
        key=self.queue.submit(title,action);self.footer.setText(title+" · 대기열에 추가");self.refresh_queue();return key
    def run_images(self,ext):
        def work():
            files=self.require(allowed=IMAGE_EXTS);quality=self.quality.value();mx=self.max_width.value() or None;my=self.max_height.value() or None
            if self.output_rule:
                for src in files:
                    dst=self.auto_result(src,"_변환","."+ext)
                    self.submit_output(dst,f"{ext.upper()} · {src.name}",lambda s=src,d=dst:image_convert(s,d,quality,mx,my))
                return
            if len(files)==1:
                out=self.save("."+ext,files[0].stem+"_변환")
                if out:self.submit_output(out,f"{ext.upper()} · {files[0].name}",lambda:image_convert(files[0],out,quality,mx,my))
            else:
                folder=QFileDialog.getExistingDirectory(self,"새 결과 저장 위치")
                if not folder:return
                outputs=[Path(folder)/(p.stem+"_변환."+ext) for p in files]
                if len({str(p).casefold() for p in outputs})!=len(outputs) or any(p.exists() for p in outputs):raise ToolError("출력 이름 충돌. 새 폴더를 선택하세요.")
                for src,dst in zip(files,outputs):self.submit_output(dst,f"{ext.upper()} · {src.name}",lambda s=src,d=dst:image_convert(s,d,quality,mx,my))
        self.safety_call(work)
    def merge_from_click(self):
        if len(self.sources) == 1:
            extra,_ = QFileDialog.getOpenFileNames(self,"뒤에 합칠 PDF 추가","","PDF (*.pdf)")
            if not extra:
                return
            self.select_files([*self.sources,*extra])
        if len(self.sources) < 2 or any(src.suffix.lower()!=".pdf" for src in self.sources):
            self.show_error("서로 다른 PDF 두 개 이상을 선택하세요.")
            return
        self.run_pdf()

    def run_pdf(self):
        def work():
            files=self.require(allowed=IMAGE_EXTS|{".pdf"});arepdf=all(x.suffix.lower()==".pdf" for x in files)
            if not arepdf and any(x.suffix.lower()==".pdf" for x in files):raise ToolError("이미지와 PDF는 각각 먼저 선택하세요.")
            out=self.auto_result(files[0],"_병합",".pdf") if self.output_rule else self.save(".pdf",files[0].stem+"_병합")
            if out:self.submit_output(out,"PDF 합치기",lambda:pdf_export(files,out) if arepdf else images_to_pdf(files,out))
        self.safety_call(work)
    def run_split(self):
        from PySide6.QtWidgets import QFormLayout, QDialogButtonBox
        from .convert import split_pdf
        def work():
            src = self.require(True,{".pdf"})[0]
            dialog = QDialog(self)
            dialog.setWindowTitle("PDF 분리")
            form = QFormLayout(dialog)
            mode = QComboBox()
            mode.addItems(["한 페이지씩 저장","쉼표로 구분한 범위별 저장"])
            expr = QLineEdit()
            expr.setPlaceholderText("예: 1-3,4-6,8")
            form.addRow("분리 방식",mode)
            form.addRow("페이지",expr)
            form.addRow(label("한 페이지씩 저장할 때 비워 두면 전체를 분리합니다.","muted"))
            controls = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
            controls.accepted.connect(dialog.accept)
            controls.rejected.connect(dialog.reject)
            form.addRow(controls)
            if dialog.exec() != QDialog.Accepted:
                return
            ranges = mode.currentIndex()==1
            expression = expr.text().strip()
            if ranges and not expression:
                raise ToolError("분리할 범위를 입력하세요.")
            parse_pages(expression)
            if self.output_rule:
                folder = self.auto_result(src,"_분할","")
                folder.mkdir()
            else:
                folder = QFileDialog.getExistingDirectory(self,"분리한 PDF를 저장할 폴더")
            if folder:
                self.submit_output(Path(folder),"PDF 분리 · "+src.name,lambda:split_pdf(src,folder,expression,ranges))
        self.safety_call(work)

    def run_page_ocr(self):
        from .page_dialog import PageDialog
        from .page_export import export_pages
        def work():
            src = self.require(True, IMAGE_EXTS|{".pdf"})[0]
            dialog = PageDialog(self, src)
            try:
                if dialog.exec() != QDialog.Accepted:
                    return
                pages = parse_pages(dialog.pages.text().strip())
                region = dialog.canvas.box
                force = dialog.force.isChecked()
                separate = dialog.separate.isChecked()
                fmt = dialog.fmt.currentData()
            finally:
                dialog.deleteLater()
            model = self.model
            if (region or force or src.suffix.lower()!=".pdf") and not model:
                self.desktop.restore()
                self.navigate("OCR")
                raise ToolError("OCR 모델을 찾을 수 없습니다.")
            if self.output_rule:
                if separate:
                    dst = self.auto_result(src,"_OCR","")
                    dst.mkdir()
                else:
                    dst = self.auto_result(src,"_OCR","."+fmt)
            elif separate:
                dst = QFileDialog.getExistingDirectory(self,"페이지별 결과 저장 폴더")
            else:
                dst = self.save("."+fmt,src.stem+"_OCR")
            if not dst:
                return
            title = ("영역 OCR" if region else "페이지 추출")+" · "+src.name
            def action():
                export_pages(src,dst,fmt,model,pages,force,region,separate)
            self.submit_output(Path(dst),title,action)
        self.safety_call(work)

    def run_pdf_edit(self):
        from PySide6.QtWidgets import QDialog,QFormLayout,QDialogButtonBox
        def work():
            src=self.require(True,{".pdf"})[0]
            dlg=QDialog(self);dlg.setWindowTitle("PDF 편집 옵션");frm=QFormLayout(dlg)
            pages=QLineEdit();pages.setPlaceholderText("1,3-5 (비워두면 전체)")
            rotation=QComboBox();rotation.addItems(["0","90","180","270"]);compress=QCheckBox("콘텐츠 스트림 무손실 압축")
            frm.addRow("페이지",pages);frm.addRow("회전 (°)",rotation);frm.addRow(compress)
            controls=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);controls.accepted.connect(dlg.accept);controls.rejected.connect(dlg.reject);frm.addRow(controls)
            if dlg.exec()!=QDialog.DialogCode.Accepted:return
            ps=parse_pages(pages.text());rot=int(rotation.currentText());comp=compress.isChecked();out=self.auto_result(src,"_변환",".pdf") if self.output_rule else self.save(".pdf",src.stem+"_변환")
            if out:self.submit_output(out,"PDF 편집",lambda:pdf_export([src],out,ps,rot,comp))
        self.safety_call(work)
    def run_pdf_images(self):
        from PySide6.QtWidgets import QInputDialog
        def work():
            src=self.require(True,{".pdf"})[0];fmt,ok=QInputDialog.getItem(self,"출력 이미지","형식",["png","jpg","webp"],0,False)
            if not ok:return
            if self.output_rule:
                folder=self.auto_result(src,"_변환","")
                folder.mkdir()
            else:
                folder=QFileDialog.getExistingDirectory(self,"출력 폴더")
            if folder:self.submit_output(Path(folder),"PDF 페이지 이미지",lambda:pdf_to_images(src,folder,fmt))
        self.safety_call(work)
    def run_zip(self):
        if len(self.sources)==1 and self.sources[0].suffix.lower()==".zip":self.run_unzip()
        else:self.run_zip_create()
    def run_zip_create(self):
        def work():
            files=self.require();out=self.save(".zip","archive")
            if out:self.submit_output(out,"ZIP 압축",lambda:create_zip(files,out))
        self.safety_call(work)
    def run_unzip(self):
        def work():
            src=self.require(True,{".zip"})[0]
            folder=QFileDialog.getExistingDirectory(self,"새 폴더를 만들 상위 위치")
            if folder:self.submit("ZIP 해제",lambda:extract_zip(src,Path(folder)/(src.stem+"_extracted")))
        self.safety_call(work)
    def selected_output(self,allow_folder=False):
        rows = self.queue_table.selectionModel().selectedRows()
        if len(rows) == 1:
            key = self.queue_table.item(rows[0].row(), 0).data(Qt.UserRole)
            path = self.outputs.get(key)
            if (path and self.queue.jobs[key].state == "complete"
                    and not path.is_symlink() and (path.is_file() or (allow_folder and path.is_dir()))):
                return path.absolute()
        self.show_error("결과 파일이 하나인 완료 작업 한 건을 선택하세요.")
        return None

    def reveal_output(self):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        path = self.selected_output(allow_folder=True)
        if not path:
            return
        if path.is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
            return
        self.reveal_path(path)

    def reveal_path(self, path):
        if sys.platform == "win32":
            import subprocess
            try:
                subprocess.Popen(["explorer.exe", "/select,", str(path)])
                return
            except OSError:
                pass
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    def register_ecm(self):
        path = self.selected_output()
        if not path:
            return
        self.register_path(path)

    def register_path(self, path):
        menu = ecm.registration_menu(path)
        if not menu:
            QMessageBox.information(self, "ECM 등록",
                "사용 가능한 ECM 메뉴를 하나로 확인하지 못했습니다. 파일 위치를 엽니다. "
                "탐색기에서 우클릭한 뒤 사내 등록 메뉴를 확인하세요.")
            self.reveal_path(path)
            return
        name, verb = menu
        question = QMessageBox(self)
        question.setTextFormat(Qt.PlainText)
        question.setWindowTitle("ECM 등록 요청")
        question.setText(f"{path}\n\nWindows의 ‘{name}’ 메뉴를 실행할까요? "
                         "사내 ECM 등록 창에서 파일과 분류를 확인하세요.")
        question.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        question.setDefaultButton(QMessageBox.No)
        if question.exec() == QMessageBox.Yes:
            def send():
                if not path.is_file() or path.is_symlink():
                    raise ToolError("결과 파일을 확인하세요.")
                ecm.invoke_menu(verb)
                self.footer.setText("ECM 메뉴 실행 요청 · 등록 여부는 사내 프로그램에서 확인하세요.")
            self.safety_call(send)

    def run_extract(self, fmt, docx_only=False):
        def work():
            searchable = fmt == "pdf"
            allowed = IMAGE_EXTS | {".pdf"}
            if not searchable:
                allowed = {".docx"} if docx_only else allowed | {".docx", ".txt"}
            files = self.require(allowed=allowed)
            model, font = self.model, self.font_path
            force = self.force_pdf.isChecked() and not searchable
            if not model and (searchable or any(p.suffix.lower() in IMAGE_EXTS for p in files)
                              or (force and any(p.suffix.lower()==".pdf" for p in files))):
                self.desktop.restore()
                self.navigate("OCR")
                raise ToolError("OCR 모델을 찾을 수 없습니다.")
            suffix = "_OCR"
            if self.output_rule:
                outputs = []
                for src in files:
                    pending = {p for key,p in self.outputs.items() if self.queue.jobs[key].state in ("queued","running")}
                    outputs.append(next_result(src,self.output_rule,suffix,"."+fmt,pending.union(outputs)))
            elif len(files) == 1:
                dst = self.save("."+fmt, files[0].stem+suffix)
                if not dst:
                    return
                outputs = [dst]
            else:
                folder = QFileDialog.getExistingDirectory(self, "새 결과 저장 위치")
                if not folder:
                    return
                outputs = [Path(folder)/(src.stem+suffix+"."+fmt) for src in files]
                if len({str(p).casefold() for p in outputs}) != len(outputs) or any(
                        p.exists() or p.is_symlink() for p in outputs):
                    raise ToolError("출력 이름 충돌. 파일 이름이나 저장 위치를 확인하세요.")

            def convert(src, out):
                spans = extract(src, model, force_pdf=force)
                if searchable:
                    export_searchable_pdf(src, out, spans, font)
                elif fmt == "txt":
                    save_text(spans, out)
                elif fmt == "json":
                    save_spans(spans, out)
                else:
                    export_workbook(spans, out, src)

            for src, out in zip(files, outputs):
                self.submit_output(out, fmt.upper()+" · "+src.name, lambda s=src,d=out: convert(s,d))
        self.safety_call(work)

    def run_searchable(self):
        self.run_extract("pdf")
    def clipboard_ocr(self):
        if not self.model:
            self.navigate("OCR")
            self.show_error("OCR 모델을 확인하세요.")
            return
        image = QApplication.clipboard().image()
        if image.isNull() or image.width()*image.height() > 60_000_000:
            self.show_error("클립보드에 지원되는 이미지가 없습니다.")
            return
        if self.selected_page == "Invoice":
            self.run_invoice(image.copy())
            return
        self.navigate("OCR",False)
        self.ocr_tabs.setCurrentIndex(0)
        self.instant.recognize(image)

    def run_invoice(self, clipboard=None):
        # QPushButton.clicked may supply a boolean.
        if isinstance(clipboard, bool):
            clipboard = None
        def work():
            src = (Path("clipboard.png") if clipboard is not None else
                   self.require(True,IMAGE_EXTS|{".pdf",".docx",".txt"})[0])
            model=self.model
            self.navigate("Invoice", False)
            force=self.force_pdf.isChecked()
            self.current_review=None;self.export_review_button.setEnabled(False);self.review_status.setText("후보 분석 대기 중…")
            for t in (self.source_table,self.field_table,self.review_table,self.items_table):t.setRowCount(0)
            self.preview.reset("처리 중…")
            def action():
                try:
                    if clipboard is not None:
                        from PIL.ImageQt import fromqimage
                        im = fromqimage(clipboard)
                        spans = read_scan(im, ocr_engine(model))
                        if not spans:
                            raise ToolError("인식된 글자가 없습니다.")
                    else:
                        spans = extract(src,model,force_pdf=force)
                    result=recognize(spans);pic=None
                    if src.suffix.lower() in IMAGE_EXTS:
                        if clipboard is None:im=open_image(src)
                        im.thumbnail((800,1000));buf=io.BytesIO();im.save(buf,"PNG");pic=buf.getvalue()
                    elif src.suffix.lower()==".pdf":
                        import pypdfium2 as pdfium
                        ordinary_pdf(src);d=pdfium.PdfDocument(src)
                        try:
                            pg=d[0]
                            try:
                                width,height=pg.get_size();bm=pg.render(scale=min(800/width,1000/height))
                                try:im=bm.to_pil().copy()
                                finally:bm.close()
                                buf=io.BytesIO();im.save(buf,"PNG");pic=buf.getvalue()
                            finally:pg.close()
                        finally:d.close()
                    self.review_events.put((src,spans,result,pic,None))
                except Exception as e:
                    self.review_events.put((src,None,None,None,str(e)));raise
            self.submit("세금계산서 후보 분석",action)
        self.safety_call(work)
    def display_review(self,src,spans,result,pic,error=None):
        if error:self.review_status.setText("분석 실패 · 확인 필요");self.preview.reset(error);return
        self.current_review=(src,spans,result);self.export_review_button.setEnabled(True)
        self.review_status.setText(f"검토 {len(result['review'])}건 · 후보 {len(result['fields'])}개")
        fill_table(self.source_table,[(s.page,s.text,f"{s.x0:.0f},{s.y0:.0f} · {s.x1:.0f},{s.y1:.0f}",s.source,s.first_text or "") for s in spans])
        names={"approval_no":"승인번호","issue_date":"작성일","supplier_id":"공급자 사업자번호","buyer_id":"공급받는자 사업자번호","supplier_name":"공급자 상호","buyer_name":"공급받는자 상호","supply":"공급가액","tax":"세액","total":"합계금액"}
        fill_table(self.field_table,[(names.get(k,k),f.raw,"원문" if f.confidence is None else f"{f.confidence:.1%}",f.page) for k,f in result["fields"].items()])
        fill_table(self.review_table,[(names.get(k,k),reason) for k,reason in result["review"]])
        fill_table(self.items_table,[i["values"] for i in result["items"]])
        if pic:
            px=QPixmap();px.loadFromData(pic);self.preview.set_picture(px)
        else:self.preview.reset("이 입력은 실제 페이지 미리보기 대신 원문 좌표로 확인하세요.")
    def export_review(self):
        if not self.current_review:return
        src,spans,result=self.current_review;out=self.save(".xlsx",src.stem+"_review")
        if out:
            self.submit_output(out, "검토 Excel 내보내기",lambda:export_workbook(spans,out,src))
    def cancel_selected(self):
        for row in {x.row() for x in self.queue_table.selectedIndexes()}:
            item=self.queue_table.item(row,0)
            if item:self.queue.cancel(item.data(Qt.ItemDataRole.UserRole))
        self.refresh_queue()
    def refresh_queue(self):
        jobs=list(self.queue.jobs.values());counts=Counter(j.state for j in jobs)
        self.queue_summary.setText(f"작업 {len(jobs)}건 · 완료 {counts['complete']} · 대기 {counts['queued']}")
        self.home_status.setText(f"완료 {counts['complete']} · 진행 {counts['running']} · 대기 {counts['queued']} · 확인 필요 {counts['failed']}" if jobs else "작업 대기열이 비어 있습니다.")
        self.all_jobs.setVisible(bool(jobs))
        for i, line in enumerate(self.recent):
            line.setVisible(i < len(jobs))
            if i < len(jobs):
                job = jobs[-1-i]
                line.setText(STATE[job.state]+"     "+line.fontMetrics().elidedText(job.title,Qt.ElideMiddle,540))
        selected={self.queue_table.item(r.row(),0).data(Qt.ItemDataRole.UserRole) for r in self.queue_table.selectedIndexes() if self.queue_table.item(r.row(),0)}
        fill_table(self.queue_table,[(j.title,STATE[j.state],j.detail) for j in jobs])
        for i,j in enumerate(jobs):
            self.queue_table.item(i,0).setData(Qt.ItemDataRole.UserRole,j.id)
            if j.id in selected:self.queue_table.selectRow(i)
        if counts["running"]:self.progress.setRange(0,0)
        else:
            self.progress.setRange(0,100);self.progress.setValue(100 if jobs and not counts["queued"] else 0)
    def poll(self):
        change=False
        while True:
            try:key,state,detail=self.queue.events.get_nowait()
            except Empty:break
            change=True
            if key in self.queue.jobs and state in ("failed","complete"):self.footer.setText(self.queue.jobs[key].title+" · "+STATE[state]+(" · "+detail if detail else ""))
        if change:
            finished = [key for key,j in self.queue.jobs.items() if j.state in ("complete","cancelled","failed")]
            for key in finished[:-200]:
                self.queue.jobs.pop(key)
                self.outputs.pop(key,None)
            self.refresh_queue()
            if self.desktop.tray and not self.isVisible() and not any(
                    j.state in ("running","queued") for j in self.queue.jobs.values()):
                self.desktop.tray.showMessage("SU Document Tools", self.home_status.text())
        while True:
            try:result=self.review_events.get_nowait()
            except Empty:break
            self.display_review(*result)
    def closeEvent(self,event):
        if any(j.state in ("queued","running") for j in self.queue.jobs.values()):
            QMessageBox.information(self,"작업 처리 중","작업 완료 후 종료해주세요.");event.ignore();return
        if self.desktop.tray:
            self.desktop.tray.hide()
        self.desktop.stop()
        self.desktop.ring.hide()
        self.timer.stop();self.queue.close();event.accept()
        if getattr(self, "standalone", False):
            QApplication.quit()

def configure_application(app):
    available=set(QFontDatabase.families())
    family=next((x for x in ("Malgun Gothic","맑은 고딕","Segoe UI Variable","Segoe UI","Noto Sans CJK KR","DejaVu Sans") if x in available),"Sans Serif")
    app.setFont(QFont(family,10));app.setApplicationName("SU Document Tools");app.setStyle("Fusion")

def main():
    enable_offline_guard()
    app=QApplication([]);configure_application(app)
    if len(sys.argv)>=3 and sys.argv[1]=="--filee-task":
        import json, os
        output = [os.environ.get("SU_OUTPUT_MODE","SameFolder"),os.environ.get("SU_OUTPUT_FOLDER","SU 결과")]
        payload = json.dumps([sys.argv[2],sys.argv[3:],output],ensure_ascii=False)
        try:
            server = explorer.activation(payload,companion=True)
        except OSError as error:
            QMessageBox.warning(None,"SU Docs",str(error))
            return 1
        if server is None:
            return 0
        window = Window(companion=True)
        window.standalone = True
        app.setQuitOnLastWindowClosed(False)
        submit = explorer.listen(server,window,companion=True)
        submit(payload)
        return app.exec()
    path = sys.argv[2] if len(sys.argv)==3 and sys.argv[1]=="--convert" else ""
    server = None
    if sys.platform == "win32":
        try:
            server = explorer.activation(path)
        except OSError as error:
            QMessageBox.warning(None, "SU Document Tools", str(error))
            return 1
        if server is None:
            return 0
    w=Window();w.standalone=True
    if server is not None:
        submit = explorer.listen(server, w)
        if path:
            submit(path)
    app.setQuitOnLastWindowClosed(False)
    if "--background" in sys.argv or path:w.background()
    else:w.show()
    return app.exec()
if __name__=="__main__":raise SystemExit(main())
