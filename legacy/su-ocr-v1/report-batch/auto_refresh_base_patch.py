# -*- coding: utf-8 -*-
"""Surgical, rollback-safe update of existing SU OCR V1 sources (no reinstallation).

Run inside the *unzipped update folder*: py -3.14 -X utf8 apply_update.py
Copies reader_auto_watch.py, and applies minimal changes to installed SU_OCR files.
Never overwrites the user's existing app.py with an older packaged copy.
"""
from __future__ import annotations

import ast
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess


def once(s: str, before: str, after: str, *, key: str) -> str:
    n = s.count(before)
    if n != 1:
        raise ValueError(f'{key}: 예상 코드 {n}회 발견(1회 필요). 어떤 파일도 변경하지 않았습니다.')
    return s.replace(before, after, 1)


def patch_app(s: str) -> str:
    if 'PDF_AUTO_WATCH_V1' in s:
        return s
    s = once(s, 'from window_capture import WindowHotkey\n',
             'from window_capture import WindowHotkey\nfrom reader_auto_watch import ReaderAutoWatcher\n', key='import')
    s = once(s, '        self.force_pdf_ocr = tk.BooleanVar(value=False)\n',
             '        self.force_pdf_ocr = tk.BooleanVar(value=False)\n'
             '        self.auto_pdf_refresh = tk.BooleanVar(value=False)\n'
             '        self.reader_auto_watch = None\n', key='state')
    s = once(s, '        buttonbar = tk.Frame(head, bg=WHITE)\n',
             '        # PDF_AUTO_WATCH_V1: optional Acrobat foreground page monitoring.\n'
             '        tk.Checkbutton(header_title, text="PDF 새로고침 반영 (Reader 화면 자동 인식)",\n'
             '                       variable=self.auto_pdf_refresh, command=self._toggle_pdf_auto_refresh,\n'
             '                       bg=WHITE, fg=INK, activebackground=WHITE, selectcolor=WHITE,\n'
             '                       font=(FONT, 9)).pack(anchor="w", pady=(5, 0))\n'
             '        buttonbar = tk.Frame(head, bg=WHITE)\n', key='checkbox')
    s = once(s, '    def _close(self):\n        self.window_hotkey.stop()\n',
             '    def _toggle_pdf_auto_refresh(self):\n'
             '        if self.auto_pdf_refresh.get():\n'
             '            if self.reader_auto_watch is None:\n'
             '                self.reader_auto_watch = ReaderAutoWatcher(self.queue, busy=lambda: self.busy)\n'
             '            self.reader_auto_watch.start()\n'
             '            self.status.set("PDF 자동 갱신 켜짐 · Reader에서 화면 변경을 감지합니다 (약 3초)")\n'
             '        else:\n'
             '            if self.reader_auto_watch is not None:\n'
             '                self.reader_auto_watch.stop()\n'
             '                self.reader_auto_watch = None\n'
             '            self.status.set("PDF 자동 갱신 꺼짐 · Ctrl+Alt+O는 계속 사용할 수 있습니다.")\n'
             '\n'
             '    def _close(self):\n'
             '        self.auto_pdf_refresh.set(False)\n'
             '        if self.reader_auto_watch is not None:\n'
             '            self.reader_auto_watch.stop()\n'
             '        self.window_hotkey.stop()\n', key='watcher lifecycle')
    s = once(s,
             "            messagebox.showerror('PDF 직접 열기 실패', f'{e}\\n\\nPDF 직접 열기는 추가 모듈(pypdfium2)이 필요합니다.\\n현재 Reader에 표시된 PDF는 Ctrl+Alt+O로 파일 설치 없이 화면을 인식할 수 있습니다.', parent=self.root)\n",
             "            from pdf_support import explain_pdf_failure\n"
             "            messagebox.showerror('PDF 직접 열기 실패', explain_pdf_failure(e, filename), parent=self.root)\n",
             key='PDF diagnostic')
    s = once(s, "                if event[0] == 'capture':\n",
             "                if event[0] == 'capture_auto':\n"
             "                    capture = event[1]\n"
             "                    if not self.auto_pdf_refresh.get() or self.busy:\n"
             "                        capture.image.close()\n"
             "                        continue\n"
             "                    self.pdf_path = None\n"
             "                    self.pdf_native_result = None\n"
             "                    self.pdf_nav.pack_forget()\n"
             "                    self._put_image(capture.image, 'Adobe Reader 자동 갱신 · ' + capture.window_title)\n"
             "                    continue\n"
             "                if event[0] == 'capture':\n", key='queue handler')
    return s


def patch_pdf(s: str) -> str:
    if 'def explain_pdf_failure(' in s:
        return s
    return s + '''\n\ndef explain_pdf_failure(error: Exception, path: str | Path) -> str:
    """Classify PDFium failures. Never bypass PDF permissions or DRM."""
    details = str(error)
    lower = details.casefold()
    if 'pypdfium2' in lower and ('필요' in details or 'no module' in lower):
        return details + '\\n\\nReader의 Ctrl+Alt+O 화면 인식은 계속 사용할 수 있습니다.'
    if 'password' in lower or '암호' in details:
        diagnosis = ('열기 암호가 필요할 수 있습니다. 권한 있는 경우 Acrobat Reader에서 여세요. '
                     '문서보안 우회는 지원하지 않습니다.')
    elif 'data format' in lower or 'format error' in lower:
        try:
            with open(path, 'rb') as fh:
                header = fh.read(1024)
            pdf_signature = b'%PDF-' in header
        except OSError:
            pdf_signature = None
        if pdf_signature is False:
            diagnosis = ('일반 PDF 헤더가 없습니다. 확장자만 PDF인 파일, 사내 DRM 포장 형식, '
                         '다른 파일 형식 또는 손상 가능성이 있습니다.')
        elif pdf_signature is True:
            diagnosis = ('PDF 헤더는 있지만 PDFium이 내용을 해석하지 못합니다. '
                         '암호화·DRM·문서 손상·비표준 구조 등 가능성이 있습니다. '
                         '이 오류만으로 원인을 확정할 수 없습니다.')
        else:
            diagnosis = '파일 헤더 검사 불가. 파일 접근 권한과 보안 상태를 확인하세요.'
    else:
        diagnosis = 'PDF 구조·파일 접근·암호화·손상 여부를 확인하세요.'
    return (f'{details}\\n\\n{diagnosis}\\n\\n'
            'Reader에서 정상 표시된다면 "PDF 새로고침 반영"을 켜거나 '
            'Reader 창에서 Ctrl+Alt+O를 눌러 현재 보이는 화면을 인식하세요.\\n'
            '원본 PDF를 해제하거나 직접 읽는 기능은 아닙니다.')
'''


def patch_window(s: str) -> str:
    old = "if '이미지 글자 추출기' in capture.window_title or 'Snapshot OCR' in capture.window_title:"
    newer = "if any(x in capture.window_title.casefold() for x in ('이미지 글자 추출기', 'snapshot ocr', 'su ocr v1')):"
    if newer in s:
        return s
    return once(s, old, newer, key='exclude self capture')


def main():
    appdata = os.environ.get('APPDATA')
    if not appdata:
        raise SystemExit('[실패] APPDATA 환경변수 없음 (Windows 전용)')
    target = Path(appdata) / 'Microsoft' / 'AddIns' / 'vsc' / '매크로' / 'SU_OCR'
    sources = {'app.py': patch_app, 'pdf_support.py': patch_pdf, 'window_capture.py': patch_window}
    src_new = Path(__file__).resolve().parent / 'reader_auto_watch.py'
    src_test = Path(__file__).resolve().parent / 'test_auto_refresh.py'
    if not src_new.exists() or not src_test.exists():
        raise SystemExit('[실패] reader_auto_watch.py 또는 test_auto_refresh.py가 같은 폴더에 없습니다.')
    candidate = {}
    try:
        for name, patch in sources.items():
            path = target / name
            original = path.read_bytes()
            has_bom = original.startswith(b'\xef\xbb\xbf')
            content = original.decode('utf-8-sig')
            updated = patch(content)
            ast.parse(updated, filename=name)
            candidate[name] = (path, original, (b'\xef\xbb\xbf' if has_bom else b'') + updated.encode('utf-8'))
        ast.parse(src_new.read_text(encoding='utf-8'))
        ast.parse(src_test.read_text(encoding='utf-8'))
        if not (target / '.venv314' / 'Scripts' / 'python.exe').exists():
            raise ValueError('SU_OCR 가상환경이 없습니다. 이전 작업을 먼저 완료하세요.')
    except (ValueError, OSError, UnicodeError, SyntaxError) as exc:
        raise SystemExit('[중단] 설치본과 호환되지 않아 파일을 수정하지 않았습니다: ' + str(exc))

    changed = [name for name, (_, before, after) in candidate.items() if before != after]
    test_target = target / 'test_auto_refresh.py'
    new_target = target / 'reader_auto_watch.py'
    if not changed and new_target.exists() and test_target.exists():
        print('[확인] 이미 자동 갱신 패치가 적용되어 있습니다.')
        return
    backup_dir = target / ('backup_before_pdf_autorefresh_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
    backup_dir.mkdir(exist_ok=False)
    for name in sources:
        shutil.copy2(target / name, backup_dir / name)
    if new_target.exists():
        shutil.copy2(new_target, backup_dir / new_target.name)
    if test_target.exists():
        shutil.copy2(test_target, backup_dir / test_target.name)
    try:
        for name in changed:
            path, before, after = candidate[name]
            tmp = path.with_name(path.name + '.pdfautorefresh.tmp')
            tmp.write_bytes(after)
            tmp.replace(path)
        shutil.copy2(src_new, new_target)
        shutil.copy2(src_test, test_target)
        # Validate in the user's actual Python 3.14 environment before reporting success.
        python_exe = target / '.venv314' / 'Scripts' / 'python.exe'
        test = subprocess.run([str(python_exe), '-X', 'utf8', '-m', 'unittest',
                               'test_auto_refresh', '-v'], cwd=str(target),
                              capture_output=True, text=True, timeout=90)
        if test.returncode != 0:
            raise RuntimeError('PDF 자동 갱신 테스트 실패:\n' +
                               test.stdout[-2000:] + '\n' + test.stderr[-4000:])
        print(test.stderr[-2500:] or test.stdout[-2500:])
    except Exception as exc:
        for name in changed:
            shutil.copy2(backup_dir / name, target / name)
        if (backup_dir / new_target.name).exists():
            shutil.copy2(backup_dir / new_target.name, new_target)
        else:
            new_target.unlink(missing_ok=True)
        if (backup_dir / test_target.name).exists():
            shutil.copy2(backup_dir / test_target.name, test_target)
        else:
            test_target.unlink(missing_ok=True)
        raise SystemExit('[실패/복구] 자동으로 원본을 복원했습니다: ' + str(exc))
    print('[완료] PDF 새로고침 반영 체크박스 / Acrobat 화면 자동 OCR 추가')
    print('[완료] 직접 열기 실패시 PDFium 오류 안내 개선')
    print('[유지] 기존 창 제목, 이미지 OCR프로그램, Ctrl+V, Ctrl+Alt+O, PDF 직접 열기')
    print('[백업] ' + str(backup_dir))
    print('[실행] 기존 SU OCR V1 바로가기 또는 run_windows.bat 사용')

if __name__ == '__main__':
    main()
