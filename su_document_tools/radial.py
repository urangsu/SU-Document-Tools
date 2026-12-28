"""Cursor menu inspired by Filee's clockwise donut (docs/Filee-LICENSE.txt)."""
from math import atan2, degrees, hypot, radians, sin, cos
import sys

from PySide6.QtCore import Qt, QRectF, QTimer, QSettings
from PySide6.QtGui import QRadialGradient, QColor, QCursor, QPainter, QPen, QFont
from PySide6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu, QStyle

CHOICES = ("Ctrl", "Ctrl+Shift", "Alt", "Shift", "끄기")
MODS = (Qt.ControlModifier, Qt.ControlModifier | Qt.ShiftModifier,
        Qt.AltModifier, Qt.ShiftModifier)
ACTIONS = (
    ("TXT", "scan", "#8e85ff"), ("Excel", "excel", "#4cd5a6"),
    ("검색 PDF", "pdf", "#ff9588"), ("계산서", "invoice", "#ffca79"),
    ("PDF 병합", "pdf", "#81baff"), ("WEBP", "image", "#e599ef"),
    ("ZIP", "zip", "#f5bd71"), ("작업 목록", "queue", "#77dedc"),
)


def segment(x, y):
    if 69 <= hypot(x, y) <= 179:
        return int((degrees(atan2(x, -y)) + 22.5) % 360 // 45)
    return -1


class Ring(QWidget):
    def __init__(self, host, icon):
        super().__init__(host, Qt.Popup | Qt.FramelessWindowHint)
        self.host = host
        self.draw_icon = icon
        self.setFixedSize(368, 368)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("원형 메뉴 · 방향키 선택 · Enter 실행 · Esc 닫기")
        self.index = -1

    def popup(self, pos):
        screen = QApplication.screenAt(pos) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        self.move(max(area.left(), min(pos.x()-184, area.right()-367)),
                  max(area.top(), min(pos.y()-184, area.bottom()-367)))
        self.index = -1
        self.show()
        self.activateWindow()
        self.setFocus()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(184, 184)
        p.setFont(QFont(self.font().family(), 10, QFont.DemiBold))
        theme = self.host.theme
        shadow = QRadialGradient(0, 2, 184)
        shadow.setColorAt(0, QColor(theme["line"]))
        shadow.setColorAt(.94, QColor(theme["line"]))
        shadow.setColorAt(1, QColor(20,20,40,0))
        p.setBrush(shadow)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(-184,-184,368,368))
        p.setBrush(Qt.NoBrush)
        for i, (title, kind, color) in enumerate(ACTIONS):
            active = i == self.index
            pen = QPen(QColor(theme["accent"] if active else theme["panel"]), 108 if active else 102)
            pen.setCapStyle(Qt.FlatCap)
            p.setPen(pen)
            p.drawArc(QRectF(-124,-124,248,248), int((71.8-45*i)*16), int(43.6*16))
            a = radians(i*45)
            x, y = 124*sin(a), -124*cos(a)
            ink = theme["ink"] if active else theme["accent"]
            self.draw_icon(p, kind, ink, x-11, y-22, 22)
            p.setPen(QColor(ink if active else theme["text"]))
            p.drawText(QRectF(x-44,y+3,88,23), Qt.AlignCenter, title)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme["panel"]))
        p.drawEllipse(QRectF(-66,-66,132,132))
        p.setPen(QColor(theme["accent"]))
        count = len(self.host.sources)
        selection = f"{count}개 선택" if count else "파일 선택"
        if count == 1:
            selection = p.fontMetrics().elidedText(self.host.sources[0].name, Qt.ElideMiddle, 110)
        p.drawText(QRectF(-64,-32,128,30), Qt.AlignCenter, selection)
        p.setPen(QColor(theme["text"]))
        p.drawText(QRectF(-64,0,128,30), Qt.AlignCenter,
                   ACTIONS[self.index][0] if self.index >= 0 else "×  닫기")
        p.end()

    def mouseMoveEvent(self, event):
        pos = event.position()
        self.index = segment(pos.x()-184, pos.y()-184)
        self.update()

    def mousePressEvent(self, event):
        self.mouseMoveEvent(event)
        self.hide()
        if event.button() == Qt.LeftButton and self.index >= 0:
            self.host.quick_action(self.index)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            self.hide()
        elif key in (Qt.Key_Return, Qt.Key_Enter) and self.index >= 0:
            self.hide()
            self.host.quick_action(self.index)
        elif key in (Qt.Key_Left, Qt.Key_Up, Qt.Key_Right, Qt.Key_Down):
            step = -1 if key in (Qt.Key_Left, Qt.Key_Up) else 1
            self.index = (self.index+step) % 8 if self.index >= 0 else 0
            self.update()

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if urls and all(u.isLocalFile() for u in urls):
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        self.mouseMoveEvent(event)
        event.acceptProposedAction()

    def dropEvent(self, event):
        self.mouseMoveEvent(event)
        if self.index >= 0:
            event.acceptProposedAction()
            self.hide()
            self.host.quick_action(self.index, [u.toLocalFile() for u in event.mimeData().urls()])


def explorer_files(hwnd):
    """Optional Windows Shell integration. Never fall back to old SU selections."""
    try:
        from win32com.client import Dispatch
        for window in Dispatch("Shell.Application").Windows():
            if window.HWND == hwnd:
                return [item.Path for item in window.Document.SelectedItems()
                        if item.IsFileSystem and not item.IsFolder]
    except Exception:
        pass
    return []


class Desktop:
    def __init__(self, host, icon, combo):
        self.host = host
        self.ring = Ring(host, icon)
        self.settings = QSettings("SU", "DocumentTools")
        self.combo = combo
        combo.addItems([m+" + 왼쪽 클릭" for m in CHOICES[:-1]] + ["마우스 단축키 끄기"])
        saved = self.settings.value("click", "Ctrl")
        combo.setCurrentIndex(CHOICES.index(saved) if saved in CHOICES else 0)
        combo.currentIndexChanged.connect(self.change)
        self.pending = None
        self.down = False
        self.tray = None
        if sys.platform == "win32":
            import ctypes
            self.api = ctypes.windll.user32
            self.api.GetForegroundWindow.restype = ctypes.c_void_p
            self.timer = QTimer(host)
            self.timer.timeout.connect(self.poll)
            if combo.currentIndex() < len(MODS):
                self.timer.start(16)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(host.style().standardIcon(QStyle.SP_FileDialogDetailedView), host)
            self.tray.setToolTip("SU Document Tools")
            menu = QMenu(host)
            menu.addAction("열기", self.restore)
            menu.addAction("원형 메뉴", lambda: self.ring.popup(QCursor.pos()))
            menu.addAction("종료", host.close)
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(lambda reason: self.restore() if reason == QSystemTrayIcon.Trigger else None)
            self.tray.show()

    def restore(self):
        self.host.showNormal()
        self.host.raise_()
        self.host.activateWindow()

    def change(self, index):
        self.pending = None
        if hasattr(self, "timer"):
            if index < len(MODS):
                self.timer.start(16)
            else:
                self.timer.stop()
        self.settings.setValue("click", CHOICES[index])

    def poll(self):
        # Observe only the mouse button and modifier states. Preserve native selection.
        index = self.combo.currentIndex()
        if (index >= len(MODS) or QApplication.activeModalWidget()
                or QApplication.activePopupWidget()):
            self.pending = None
            return
        down = bool(self.api.GetAsyncKeyState(1) & 0x8000)
        if down == self.down:
            return
        self.down = down
        pos = QCursor.pos()
        if down:
            self.pending = None
            if QApplication.queryKeyboardModifiers() == MODS[index]:
                self.pending = (pos, self.api.GetForegroundWindow())
        elif self.pending:
            start, hwnd = self.pending
            self.pending = None
            if (start-pos).manhattanLength() > QApplication.startDragDistance():
                return
            if hwnd != self.api.GetForegroundWindow():
                return
            if not self.host.isActiveWindow():
                self.host.replace_files(explorer_files(hwnd))
            self.ring.popup(pos)
