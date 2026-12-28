"""Windows Ctrl+right click. Only consume this chord, never a plain right click."""
import ctypes
from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication

DOWN, UP = 0x204, 0x205


class RightClick:
    def __init__(self, desktop):
        self.desktop = desktop
        self.api = desktop.api
        self.handle = None
        self.pressed = None

    def install(self):
        if self.handle:
            return True
        ptr, result = ctypes.c_void_p, ctypes.c_ssize_t
        callback_type = ctypes.WINFUNCTYPE(result, ctypes.c_int, ctypes.c_size_t, result)
        self.api.CallNextHookEx.argtypes = [ptr, ctypes.c_int, ctypes.c_size_t, result]
        self.api.CallNextHookEx.restype = result
        self.api.SetWindowsHookExW.argtypes = [ctypes.c_int, callback_type, ptr, ctypes.c_uint]
        self.api.SetWindowsHookExW.restype = ptr
        self.api.UnhookWindowsHookEx.argtypes = [ptr]
        module = ctypes.windll.kernel32.GetModuleHandleW
        module.restype = ptr

        def callback(code, message, data):
            if code >= 0 and message in (DOWN, UP) and self.consume(message):
                return 1
            return self.api.CallNextHookEx(None, code, message, data)

        self.callback = callback_type(callback)
        self.handle = self.api.SetWindowsHookExW(14, self.callback, module(None), 0)
        return bool(self.handle)

    def stop(self):
        if self.handle:
            self.api.UnhookWindowsHookEx(self.handle)
            self.handle = None
        self.pressed = None

    def consume(self, message):
        if message == DOWN:
            self.pressed = None
            if (not self.api.GetAsyncKeyState(0x11) & 0x8000
                    or any(self.api.GetAsyncKeyState(key) & 0x8000 for key in (0x10,0x12,0x5B,0x5C))
                    or QApplication.activeModalWidget() or QApplication.activePopupWidget()):
                return False
            self.pressed = (QCursor.pos(), self.api.GetForegroundWindow())
            return True
        if message != UP or self.pressed is None:
            return False
        start, hwnd = self.pressed
        self.pressed = None
        pos = QCursor.pos()
        if (start-pos).manhattanLength() <= QApplication.startDragDistance():
            # Do not perform Explorer COM lookups or display a popup inside the hook.
            QTimer.singleShot(0, lambda:self.desktop.open_at(pos, hwnd))
        return True
