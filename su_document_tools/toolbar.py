"""Editable task lists shared by the preview and the live radial menu."""
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QLabel,
                               QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget)

LABELS = {
    "txt": "TXT", "xlsx": "Excel", "search": "검색 PDF", "invoice": "계산서",
    "merge": "PDF 병합", "webp": "WEBP", "zip": "ZIP", "ecm": "ECM 등록",
    "jpg": "JPG", "png": "PNG", "json": "좌표 JSON", "edit": "PDF 편집",
    "pages": "부분 OCR", "split": "PDF 분리",
    "render": "PDF→이미지", "docx": "DOCX→TXT", "paste": "붙여넣기",
}
DEFAULTS = {
    "문서": ("txt", "xlsx", "search", "invoice", "merge", "webp", "zip", "ecm"),
    "이미지": ("png", "jpg", "webp", "merge", "search", "txt"),
    "PDF": ("merge", "split", "edit", "render", "pages", "search", "txt", "xlsx", "ecm"),
}
MIN_ITEMS, MAX_ITEMS = 3, 10


def load_tasks(settings, profile):
    raw = settings.value("toolbar/" + profile)
    items = raw.split(",") if isinstance(raw, str) else []
    if (MIN_ITEMS <= len(items) <= MAX_ITEMS and len(items) == len(set(items))
            and all(key in LABELS for key in items)):
        return items
    return list(DEFAULTS[profile])


class ToolbarEditor(QWidget):
    def __init__(self, host, preview):
        super().__init__()
        self.host = host
        self.preview = preview
        self.settings = QSettings("SU", "DocumentTools")
        self.profile = self.settings.value("toolbar/current", "문서")
        if self.profile not in DEFAULTS:
            self.profile = "문서"
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        tabs = QHBoxLayout()
        self.tabs = {}
        for name in DEFAULTS:
            tab = QPushButton(name)
            tab.setCheckable(True)
            tab.clicked.connect(lambda checked=False, n=name: self.switch(n))
            self.tabs[name] = tab
            tabs.addWidget(tab)
        layout.addLayout(tabs)
        self.listing = QListWidget()
        self.listing.setDragDropMode(QAbstractItemView.InternalMove)
        self.listing.setDefaultDropAction(Qt.MoveAction)
        self.listing.setAccessibleName("12시부터 시계 방향으로 배치")
        self.listing.currentRowChanged.connect(self.highlight)
        self.listing.model().rowsMoved.connect(self.reordered)
        layout.addWidget(self.listing, 1)
        controls = QHBoxLayout()
        self.up = QPushButton("↑")
        self.down = QPushButton("↓")
        self.remove = QPushButton("빼기")
        self.reset = QPushButton("기본값 복원")
        for button, title, action in (
            (self.up, "앞으로 이동", lambda: self.move_task(-1)),
            (self.down, "뒤로 이동", lambda: self.move_task(1)),
            (self.remove, "선택한 작업 빼기", self.remove_task),
            (self.reset, "현재 구성만 초기화", self.restore_defaults),
        ):
            button.setToolTip(title)
            button.setAccessibleName(title)
            button.clicked.connect(action)
            controls.addWidget(button)
        layout.addLayout(controls)
        new = QHBoxLayout()
        self.available = QComboBox()
        self.available.setAccessibleName("추가할 작업")
        self.add = QPushButton("+ 추가")
        self.add.setObjectName("primary")
        self.add.clicked.connect(self.add_task)
        new.addWidget(self.available, 1)
        new.addWidget(self.add)
        layout.addLayout(new)
        self.status = QLabel()
        self.status.setObjectName("muted")
        layout.addWidget(self.status)
        self.switch(self.profile, save=False)

    def switch(self, name, save=True):
        self.profile = name
        for key, button in self.tabs.items():
            button.setChecked(key == name)
        self.host.tasks = load_tasks(self.settings, name)
        self.refresh(0, save)

    def refresh(self, row, save=True):
        tasks = self.host.tasks
        self.listing.blockSignals(True)
        self.listing.clear()
        for key in tasks:
            item = QListWidgetItem(LABELS[key])
            item.setData(Qt.UserRole, key)
            self.listing.addItem(item)
        self.listing.blockSignals(False)
        self.listing.setCurrentRow(row)
        self.available.clear()
        for key, text in LABELS.items():
            if key not in tasks:
                self.available.addItem(text, key)
        self.add.setEnabled(len(tasks) < MAX_ITEMS)
        self.persist(save)

    def persist(self, save=True):
        if save:
            self.settings.setValue("toolbar/current", self.profile)
            self.settings.setValue("toolbar/" + self.profile, ",".join(self.host.tasks))
            self.settings.sync()
        message = "변경 사항 자동 저장" if self.settings.status() == QSettings.NoError else "설정 저장 실패"
        self.status.setText(f"{len(self.host.tasks)} / {MAX_ITEMS}개   ·   최소 {MIN_ITEMS}개   ·   {message}")
        self.preview.index = -1
        self.preview.update()
        if hasattr(self.host, "desktop"):
            self.host.desktop.ring.hide()

    def highlight(self, row):
        count = len(self.host.tasks)
        self.up.setEnabled(row > 0)
        self.down.setEnabled(0 <= row < count-1)
        self.remove.setEnabled(row >= 0 and count > MIN_ITEMS)
        self.preview.selected = row
        self.preview.update()

    def reordered(self, *args):
        self.host.tasks = [self.listing.item(i).data(Qt.UserRole) for i in range(self.listing.count())]
        self.highlight(self.listing.currentRow())
        self.persist()

    def move_task(self, delta):
        row = self.listing.currentRow()
        dest = row + delta
        tasks = self.host.tasks
        if row >= 0 and 0 <= dest < len(tasks):
            tasks.insert(dest, tasks.pop(row))
            self.refresh(dest)

    def add_task(self):
        key = self.available.currentData()
        tasks = self.host.tasks
        if key in LABELS and key not in tasks and len(tasks) < MAX_ITEMS:
            tasks.append(key)
            self.refresh(len(tasks)-1)

    def remove_task(self):
        row = self.listing.currentRow()
        tasks = self.host.tasks
        if row >= 0 and len(tasks) > MIN_ITEMS:
            tasks.pop(row)
            self.refresh(min(row, len(tasks)-1))

    def restore_defaults(self):
        self.host.tasks = list(DEFAULTS[self.profile])
        self.refresh(0)
