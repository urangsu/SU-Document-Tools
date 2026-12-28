"""Opt-in, offline watcher of *visible* Adobe Acrobat Reader pages.

No PDF files, clipboard, passwords, or documents are opened. The module
periodically samples the foreground Adobe Reader window **only while enabled**.
A changed page must be stable for two samples before it is queued for OCR.
No Tk calls run on this thread. Data never leaves this process.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import logging
import os
import queue
import threading
from PIL import Image

from window_capture import _capture_visible_foreground, Capture


READER_TOKENS = ('adobe acrobat', 'acrobat reader', 'adobe reader', 'acrobat pro')


def is_adobe_reader_title(title: str) -> bool:
    low = title.casefold()
    return any(token in low for token in READER_TOKENS)


def foreground_reader_title() -> str | None:
    """Fast foreground metadata check. Never captures any screen content."""
    if os.name != 'nt':
        return None
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    n = user32.GetWindowTextLengthW(hwnd)
    if not n:
        return None
    buffer = ctypes.create_unicode_buffer(min(n + 1, 1024))
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowTextW(hwnd, buffer, len(buffer))
    title = buffer.value
    return title if is_adobe_reader_title(title) else None


def visual_fingerprint(image: Image.Image, title: str) -> bytes:
    """Reduced, quantized pixels tolerate tiny anti-aliasing fluctuations.

    Include window title so switching between PDFs with the same visible page
    can also trigger a refresh. Never hash/copy entire original document to disk.
    """
    thumb = image.convert('L').resize((128, 128), Image.Resampling.BOX)
    quantized = bytes(v // 12 for v in thumb.tobytes())
    return sha256(title.encode('utf-8', 'replace') + b'\0' + quantized).digest()


class ReaderAutoWatcher:
    def __init__(self, sink: queue.Queue, *, busy=lambda: False,
                 check_front=foreground_reader_title,
                 capture=_capture_visible_foreground,
                 interval: float = 1.4):
        self.sink = sink
        self.busy = busy
        self.check_front = check_front
        self.capture = capture
        self.interval = max(0.3, float(interval))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._candidate: bytes | None = None
        self._candidate_count = 0
        self._last_submitted: bytes | None = None
        self.error = ''

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True,
                                        name='su-ocr-reader-auto-watch')
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        # Do not wait on image capture from GUI thread. The loop exits soon.

    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                self._tick()
            except Exception as exc:
                self.error = str(exc)
                logging.warning('Adobe Reader auto-watch sample failed: %s', exc)
                # Transient Adobe transitions, unavailable display, and crop
                # detection failures should never produce recurring popups.

    def _tick(self) -> None:
        if self._stop.is_set() or self.busy():
            return
        title = self.check_front()
        if not title:
            # Do not reset _last_submitted: switching to SU OCR and back
            # should not rerun OCR for exactly the same page.
            self._candidate = None
            self._candidate_count = 0
            return
        capture = self.capture()
        if not is_adobe_reader_title(capture.window_title):
            capture.image.close()
            return
        try:
            fingerprint = visual_fingerprint(capture.image, capture.window_title)
            if fingerprint != self._candidate:
                self._candidate = fingerprint
                self._candidate_count = 1
                return
            self._candidate_count += 1
            if self._candidate_count < 2 or fingerprint == self._last_submitted or self.busy():
                return
            if self._stop.is_set():
                return
            self._last_submitted = fingerprint
            self.sink.put(('capture_auto', capture))
            capture = None  # ownership passed to GUI event queue
        finally:
            if capture is not None:
                capture.image.close()
