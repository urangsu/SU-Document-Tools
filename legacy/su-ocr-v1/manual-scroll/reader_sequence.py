"""Visible-page OCR collector for a user-scrolled Adobe Reader window.

Start in SU OCR, return to Adobe Reader, scroll or turn pages manually.
Captures a stable visible page after it stops changing; waits for OCR before
accepting the next screen.  Never sends keystrokes or reads a PDF file.
"""
from __future__ import annotations

from hashlib import sha256
import queue
import threading
import time

from PIL import Image
from reader_auto_watch import foreground_reader_title, is_adobe_reader_title
from window_capture import _capture_visible_foreground


class ReaderControlError(RuntimeError):
    pass


def report_page_fingerprint(image: Image.Image, title: str) -> bytes:
    """Stable low-resolution fingerprint of currently visible page pixels."""
    thumb = image.convert('L').resize((224, 224), Image.Resampling.BOX)
    return sha256(title.encode('utf-8','replace') + b'\0' + bytes(v // 7 for v in thumb.tobytes())).digest()


class ForegroundReader:
    """Only capture the foreground Reader window; don't focus/drive other apps."""
    def is_active(self):
        return foreground_reader_title() is not None

    def capture(self):
        cap = _capture_visible_foreground()
        if not is_adobe_reader_title(cap.window_title):
            cap.image.close()
            raise ReaderControlError('현재 활성 창이 Acrobat Reader가 아닙니다.')
        return cap


class ReaderSequence:
    """Foreground page stability watcher with single-flight OCR acknowledgement."""
    def __init__(self, sink: queue.Queue, transport=None, *, limit=300,
                 sample_delay=0.42, stable_samples=3, ack_timeout=120.0):
        self.sink = sink
        self.transport = transport
        self.limit = int(limit)
        self.sample_delay = max(.05, float(sample_delay))
        self.stable_samples = max(2, int(stable_samples))
        self.ack_timeout = float(ack_timeout)
        self._stop = threading.Event()
        self._ack = threading.Event()
        self._ack_ok = False
        self._thread = None

    def start(self):
        if self._thread and self._thread.is_alive():
            raise ReaderControlError('보고서 수집이 이미 실행 중입니다.')
        self._stop.clear()
        self._ack.clear()
        self._thread = threading.Thread(target=self._run, daemon=True,
                                        name='su-ocr-manual-scroll-capture')
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._ack.set()

    def confirm(self, ok=True):
        self._ack_ok = bool(ok)
        self._ack.set()

    def _delay(self):
        return not self._stop.wait(self.sample_delay)

    def _run(self):
        candidate = None
        stable = 0
        title = None
        seen = set()
        try:
            self.transport = self.transport or ForegroundReader()
            self.sink.put(('sequence_status',
                '보고서 수집 준비 · Acrobat으로 이동해 페이지를 직접 넘기세요. 화면이 멈추면 OCR합니다.'))
            while not self._stop.is_set():
                if not self.transport.is_active():
                    candidate, stable = None, 0
                    if not self._delay():
                        break
                    continue
                try:
                    cap = self.transport.capture()
                except ReaderControlError:
                    if not self._delay():
                        break
                    continue
                except Exception:
                    # Acrobat can be repainting or temporarily not capturable.
                    if not self._delay():
                        break
                    continue
                if title is not None and cap.window_title.strip().casefold() != title.strip().casefold():
                    cap.image.close()
                    raise ReaderControlError('다른 PDF가 표시됐습니다. 기존 보고서를 저장한 뒤 다시 시작하세요.')
                fp = report_page_fingerprint(cap.image, cap.window_title)
                if fp == candidate:
                    stable += 1
                else:
                    candidate, stable = fp, 1
                if fp in seen or stable < self.stable_samples:
                    cap.image.close()
                    if not self._delay():
                        break
                    continue
                if title is None:
                    title = cap.window_title
                self._ack_ok = False
                self._ack.clear()
                self.sink.put(('sequence_capture', cap))
                # Never capture another page while the previous OCR is pending.
                if not self._ack.wait(self.ack_timeout):
                    raise ReaderControlError('OCR가 제한 시간 내에 완료되지 않아 수집을 중단했습니다.')
                if self._stop.is_set():
                    break
                if not self._ack_ok:
                    raise ReaderControlError('OCR 처리에 실패해 수집을 중단했습니다. 저장 가능한 결과는 유지됩니다.')
                seen.add(fp)
                self.sink.put(('sequence_status',
                    f'현재 {len(seen)}개 화면 수집 완료 · Acrobat에서 다음 페이지로 직접 이동하세요.'))
                if len(seen) >= self.limit:
                    self.sink.put(('sequence_end', f'안전 제한 {self.limit}개 화면 도달'))
                    break
                candidate, stable = None, 0
                if not self._delay():
                    break
        except Exception as exc:
            if not self._stop.is_set():
                self.sink.put(('sequence_error', str(exc)))
