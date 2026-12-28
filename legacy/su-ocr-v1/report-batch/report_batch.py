"""In-memory, non-destructive accumulation of explicitly visible page OCR results.

No PDF-file access, filesystem writes or screenshots within this module; no
network communication. The GUI controls when/how a visible page is captured.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import tempfile


@dataclass
class ReportPage:
    sequence: int
    page_label: int
    fingerprint: bytes
    window_title: str
    text: str
    raw_text: str


class ReportBatch:
    def __init__(self, start_page: int = 1):
        self.pages: list[ReportPage] = []
        self.start_page = self._validate_start(start_page)
        self.document_title: str | None = None
        self._seen: set[bytes] = set()

    @staticmethod
    def _validate_start(number: int) -> int:
        n = int(number)
        if not 1 <= n <= 99999:
            raise ValueError('시작 쪽 번호는 1~99999 사이여야 합니다.')
        return n

    def set_start_page(self, number: int) -> None:
        if self.pages:
            raise ValueError('쪽 번호를 바꾸려면 수집 내용을 먼저 초기화하세요.')
        self.start_page = self._validate_start(number)

    def clear(self) -> None:
        self.pages.clear()
        self.document_title = None
        self._seen.clear()

    def has_page(self, fingerprint: bytes) -> bool:
        return fingerprint in self._seen

    def validate_document(self, title: str) -> bool:
        # Acrobat tab titles identify separate file contexts. Refuse mixing
        # pages from another PDF without a deliberate reset; no blind append.
        return self.document_title is None or title.strip().casefold() == self.document_title.strip().casefold()

    def add_page(self, fingerprint: bytes, title: str, text: str, raw_text: str = '') -> ReportPage | None:
        if self.has_page(fingerprint):
            return None
        if not self.validate_document(title):
            raise ValueError('다른 PDF 창 제목이 감지됐습니다. 기존 모음을 저장한 후 초기화하세요.')
        if not self.document_title:
            self.document_title = title.strip()
        record = ReportPage(
            sequence=len(self.pages) + 1,
            page_label=self.start_page + len(self.pages),
            fingerprint=fingerprint,
            window_title=title.strip(),
            text=(text or '').strip(),
            raw_text=(raw_text or '').strip(),
        )
        self.pages.append(record)
        self._seen.add(fingerprint)
        return record

    def revise_last(self, text: str) -> ReportPage:
        if not self.pages:
            raise ValueError('수집한 페이지가 없습니다.')
        self.pages[-1].text = text.strip()
        return self.pages[-1]

    def render(self, kind: str = 'txt') -> str:
        if kind not in ('txt', 'md'):
            raise ValueError('저장 형식은 txt 또는 md입니다.')
        if not self.pages:
            return ''
        title = self.document_title or 'Acrobat Reader 화면'
        if kind == 'md':
            parts = ['# 보고서 연속 OCR', '', f'> 원본 창: {title}',
                     f'> 수집 페이지: {len(self.pages)}쪽',
                     '> 페이지 번호는 사용자가 지정한 시작 번호와 수집 순서 기준입니다. PDF 원본의 실제 번호 검증이 아닙니다.', '']
            for p in self.pages:
                parts += [f'## {p.page_label}쪽 (수집 {p.sequence})', '', p.text or '[텍스트 미검출 — 원본 확인 필요]', '']
        else:
            parts = ['[보고서 연속 OCR]', f'원본 창: {title}',
                     f'수집 페이지: {len(self.pages)}쪽',
                     '※ 쪽 번호는 수집 순서 기준이며, PDF 원본의 실제 번호를 자동 확인한 것은 아닙니다.', '']
            for p in self.pages:
                parts += [f'========== [{p.page_label}쪽 · 수집 {p.sequence}] ==========',
                          p.text or '[텍스트 미검출 — 원본 확인 필요]', '']
        return '\n'.join(parts).rstrip() + '\n'

    def save(self, destination: str | Path) -> Path:
        """Atomic export; UTF-8 BOM allows Excel/Notepad Korean display."""
        path = Path(destination)
        kind = path.suffix.lower().lstrip('.')
        content = self.render(kind)
        if not content:
            raise ValueError('수집한 페이지가 없습니다.')
        if not path.parent.is_dir():
            raise OSError(f'대상 폴더가 없습니다: {path.parent}')
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8-sig', newline='\n',
                                             suffix='.tmp', prefix='.su_ocr_',
                                             dir=path.parent, delete=False) as stream:
                temp = Path(stream.name)
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            temp.replace(path)
            return path
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
