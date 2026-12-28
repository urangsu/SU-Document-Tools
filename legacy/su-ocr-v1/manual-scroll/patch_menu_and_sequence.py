# -*- coding: utf-8 -*-
"""SU OCR installed report-bar -> menubar, manual-scroll Reader page capture.

Works against the *installed* V1 Report Batch Update, keeps every other module.
Check first, back up, install atomically, verify, rollback on any test failure.
"""
from __future__ import annotations
import ast
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess


MARKER = 'SU_OCR_MENU_AUTO_SEQUENCE_V1'
MANUAL_MARKER = 'SU_OCR_MANUAL_SCROLL_V1'


def once(s, old, new, label):
    n = s.count(old)
    if n != 1:
        raise ValueError(f'{label}: 현재 설치 코드와 일치하지 않습니다 ({n}회). 중단하며 설치본은 수정하지 않습니다.')
    return s.replace(old,new,1)


def transform(s):
    if MANUAL_MARKER in s:
        return s
    if MARKER in s:
        if "label='보고서 OCR 시작 (직접 스크롤)'" in s:
            # A repackage of the menu patch may be present without a version marker.
            s+='\n# '+MANUAL_MARKER+'\n'
            ast.parse(s)
            return s
        # Some computers may already have installed the earlier auto-keypress patch.
        # Preserve its existing menubar and switch the behavior to manual scroll.
        s=once(s,"label='PDF 보고서 자동 OCR 시작'",
                 "label='보고서 OCR 시작 (직접 스크롤)'", 'existing-menu-start')
        s=once(s,"label='PDF 보고서 자동 OCR 중지'",
                 "label='보고서 OCR 중지'", 'existing-menu-stop')
        s=s.replace("        tools_menu.add_command(label='수집한 전체 텍스트 저장', command=self._batch_save)\n", "")
        s=s.replace('PDF 자동 OCR 시작 · Acrobat 창을 활성화하고 첫 페이지를 캡처합니다. 중지는 도구 메뉴에서 가능합니다.',
                    '보고서 OCR 수집 시작 · Acrobat에서 직접 스크롤하세요. 화면이 안정되면 OCR 결과를 쌓습니다.')
        s=s.replace('PDF 보고서 {len(self.batch_store.pages)}쪽 OCR 완료 · 다음 페이지 자동 이동 중…',
                    '보고서 {len(self.batch_store.pages)}개 화면 OCR 완료 · 다음 페이지로 직접 이동하세요.')
        s+='\n# '+MANUAL_MARKER+'\n'
        ast.parse(s)
        return s
    for expected in ('SU_OCR_BATCH_REPORT_V1', 'PDF_AUTO_WATCH_V1',
                     'def _batch_toggle(self):','def _batch_finish_page(self, job, raw_text):'):
        if expected not in s:
            raise ValueError(f'선행 패치 누락: {expected}. 이 패치는 이전 보고서 연속 OCR 설치본 전용입니다.')
    s=once(s,'from report_batch import ReportBatch\n',
           'from report_batch import ReportBatch\nfrom reader_sequence import ReaderSequence, report_page_fingerprint\n', 'import')
    s=once(s,'        self.batch_deferred = None\n        self.batch_owns_watcher = False\n',
           '        self.batch_deferred = None\n        self.batch_owns_watcher = False\n'
           '        self.reader_sequence = None  # '+MARKER+'\n', 'controller-state')
    # Previously expanded 2-row action bar and top header watch checkbox.
    start=s.index('        # SU_OCR_BATCH_REPORT_V1: optional page-by-page collection')
    stop=s.index('        panes = tk.PanedWindow(', start)
    s=s[:start]+s[stop:]
    checkbox_begin=s.index('        # PDF_AUTO_WATCH_V1: optional Acrobat foreground page monitoring.')
    checkbox_end=s.index('        buttonbar = tk.Frame(head, bg=WHITE)',checkbox_begin)
    s=s[:checkbox_begin]+s[checkbox_end:]
    # Native menubar does not consume one more content row or new toolbar space.
    s=once(s,'    def _make_ui(self):\n        head = tk.Frame(','''
    def _make_ui(self):
        menubar = tk.Menu(self.root, tearoff=False)
        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label='이미지·PDF 열기   Ctrl+O', command=self.open_file)
        file_menu.add_command(label='PDF 직접 열기', command=self.open_pdf)
        file_menu.add_separator()
        file_menu.add_command(label='현재 OCR 텍스트 저장', command=self.save_txt)
        file_menu.add_command(label='보고서 전체 TXT·MD 저장', command=self._batch_save)
        file_menu.add_separator()
        file_menu.add_command(label='종료', command=self._close)
        menubar.add_cascade(label='파일', menu=file_menu)
        view_menu = tk.Menu(menubar, tearoff=False)
        view_menu.add_checkbutton(label='PDF 새로고침 반영', variable=self.auto_pdf_refresh,
                                  command=self._toggle_pdf_auto_refresh)
        menubar.add_cascade(label='보기', menu=view_menu)
        tools_menu = tk.Menu(menubar, tearoff=False)
        tools_menu.add_command(label='보고서 OCR 시작 (직접 스크롤)', command=self._sequence_start)
        tools_menu.add_command(label='보고서 OCR 중지', command=self._sequence_stop)
        tools_menu.add_separator()
        tools_menu.add_command(label='수집한 전체 텍스트 보기', command=self._batch_preview)
        tools_menu.add_command(label='보고서 수집 초기화', command=self._batch_clear)
        menubar.add_cascade(label='도구', menu=tools_menu)
        help_menu = tk.Menu(menubar, tearoff=False)
        help_menu.add_command(label='열린 PDF 화면 인식 방법', command=self._window_help)
        menubar.add_cascade(label='도움말', menu=help_menu)
        self.root.configure(menu=menubar)
        head = tk.Frame(''', 'native-menu')

    method_start=s.index('    def _batch_toggle(self):')
    method_end=s.index('    def _toggle_pdf_auto_refresh(self):', method_start)
    methods='''    def _sequence_start(self):
        """User starts, then manually scrolls in Acrobat while pages are captured."""
        if self.batch_enabled.get():
            self.status.set('보고서 OCR 수집 중입니다. 도구 > 보고서 OCR 중지로 멈출 수 있습니다.')
            return
        if self.reader_sequence is not None and self.reader_sequence._thread is not None and self.reader_sequence._thread.is_alive():
            self.status.set('이전 수집 작업이 종료되는 중입니다. 종료를 확인한 뒤 다시 시작하세요.')
            return
        if self.busy or self.batch_pending:
            messagebox.showwarning('PDF 자동 OCR', '현재 OCR이 끝난 뒤 시작하세요.', parent=self.root)
            return
        if self.batch_store.pages:
            if not messagebox.askyesno('보고서 새로 시작',
                    f'현재 {len(self.batch_store.pages)}쪽이 저장되지 않았을 수 있습니다.\\n'
                    '기존 수집 기록을 초기화하고 새로 시작할까요?', parent=self.root):
                return
            self.batch_store.clear()
        self.batch_start_page.set('1')
        self.batch_count.set('수집 0쪽')
        if self.auto_pdf_refresh.get():
            self.auto_pdf_refresh.set(False)
            self._toggle_pdf_auto_refresh()
        self.batch_enabled.set(True)
        self.reader_sequence = ReaderSequence(self.queue)
        try:
            self.reader_sequence.start()
        except Exception as exc:
            self.batch_enabled.set(False)
            self.reader_sequence = None
            messagebox.showerror('PDF 자동 OCR 시작 실패', str(exc), parent=self.root)
            return
        self.status.set('보고서 OCR 수집 시작 · Acrobat에서 직접 스크롤하세요. 화면이 안정되면 OCR 결과를 쌓습니다.')

    def _sequence_stop(self):
        if self.reader_sequence is not None:
            self.reader_sequence.stop()
        self.batch_enabled.set(False)
        self.status.set(f'보고서 OCR 중지 · {len(self.batch_store.pages)}쪽 누적 보존 · 도구 메뉴에서 저장할 수 있습니다.')

    def _sequence_end(self, detail):
        if self.reader_sequence is not None:
            self.reader_sequence.stop()
        self.batch_enabled.set(False)
        self.status.set(f'보고서 OCR 종료 · {len(self.batch_store.pages)}쪽 수집 · {detail} · 도구 > 저장')
        self.root.after(150, self.root.lift)  # Show user that auto collection is finished

    def _batch_capture(self, capture):
        title = capture.window_title
        if not self.batch_enabled.get() or not is_adobe_reader_title(title):
            capture.image.close()
            if self.reader_sequence:
                self.reader_sequence.confirm(False)
            return
        if not self.batch_store.validate_document(title):
            capture.image.close()
            if self.reader_sequence:
                self.reader_sequence.confirm(False)
            self.status.set('처리 중 다른 PDF가 감지됐습니다. 현재 결과를 저장하고 다시 시작하세요.')
            return
        fp = report_page_fingerprint(capture.image, title)
        if self.batch_store.has_page(fp) or self.busy or self.batch_pending:
            capture.image.close()
            if self.reader_sequence:
                self.reader_sequence.confirm(False)
            self.status.set('같은 페이지 또는 진행 중 OCR이 있어 자동 수집을 중단합니다.')
            return
        self.pdf_path = None
        self.pdf_native_result = None
        self.pdf_nav.pack_forget()
        self._put_image(capture.image, '보고서 OCR · ' + title)
        self.batch_pending = {'job': self.job_id, 'fingerprint': fp, 'title': title}

    def _batch_finish_page(self, job, raw_text):
        pending = self.batch_pending
        if not pending or pending['job'] != job:
            return
        self.batch_pending = None
        try:
            page = self.batch_store.add_page(pending['fingerprint'], pending['title'],
                       self.editor.get('1.0', 'end-1c'), raw_text)
        except ValueError as exc:
            if self.reader_sequence:
                self.reader_sequence.confirm(False)
            self.status.set(f'보고서 자동 OCR 중단: {exc}')
            return
        self.batch_count.set(f'수집 {len(self.batch_store.pages)}쪽')
        if page is None:
            if self.reader_sequence:
                self.reader_sequence.confirm(False)
            return
        if self.batch_enabled.get():
            self.status.set(f'보고서 {len(self.batch_store.pages)}개 화면 OCR 완료 · 다음 페이지로 직접 이동하세요.')
        else:
            self.status.set(f'PDF 보고서 중지 · 진행 중이던 쪽까지 {len(self.batch_store.pages)}쪽 수집됨 · 도구 > 저장')
        if self.reader_sequence:
            self.reader_sequence.confirm(True)

    def _batch_preview(self):
        content = self.batch_store.render('txt')
        if not content:
            messagebox.showinfo('보고서 OCR', '아직 수집한 페이지가 없습니다.', parent=self.root)
            return
        popup = tk.Toplevel(self.root)
        popup.title('PDF 보고서 OCR · 전체 내용')
        popup.geometry('800x660')
        editor = tk.Text(popup, wrap='word', font=(FONT,10), undo=False)
        editor.pack(fill='both', expand=True, padx=12, pady=12)
        editor.insert('1.0', content)
        editor.config(state='disabled')

    def _batch_save(self):
        if not self.batch_store.pages:
            messagebox.showinfo('보고서 저장', '수집한 페이지가 없습니다.', parent=self.root)
            return
        destination = filedialog.asksaveasfilename(
            title='PDF 보고서 OCR 저장', initialfile='SU_OCR_보고서.txt',
            defaultextension='.txt',
            filetypes=[('텍스트 파일', '*.txt'), ('Markdown 문서','*.md')],
            parent=self.root)
        if not destination:
            return
        try:
            output = self.batch_store.save(destination)
            self.status.set(f'보고서 {len(self.batch_store.pages)}쪽 저장 완료 · {output}')
        except (OSError, ValueError) as exc:
            messagebox.showerror('보고서 저장 실패', str(exc), parent=self.root)

    def _batch_clear(self):
        if self.batch_enabled.get() or self.busy:
            messagebox.showwarning('수집 초기화', '보고서 OCR을 먼저 중지하세요.', parent=self.root)
            return
        if self.batch_store.pages and not messagebox.askyesno('보고서 초기화',
                f'{len(self.batch_store.pages)}쪽 기록을 지우시겠습니까? 저장하지 않았다면 복구할 수 없습니다.',
                parent=self.root):
            return
        self.batch_store.clear()
        self.batch_count.set('수집 0쪽')
        self.status.set('보고서 수집 내용 초기화 완료')

'''
    s=s[:method_start]+methods+s[method_end:]
    # Stop switch during concurrent batch, don't restart existing legacy watcher.
    s=once(s,'    def _toggle_pdf_auto_refresh(self):\n        if self.auto_pdf_refresh.get():\n',
           '    def _toggle_pdf_auto_refresh(self):\n'
           '        if self.auto_pdf_refresh.get() and self.batch_enabled.get():\n'
           '            self.auto_pdf_refresh.set(False)\n'
           '            self.status.set("보고서 자동 OCR 중에는 PDF 수동 자동 갱신을 함께 켤 수 없습니다.")\n'
           '            return\n'
           '        if self.auto_pdf_refresh.get():\n', 'watcher-mutual-exclusion')
    s=once(s,'    def _close(self):\n        self.batch_enabled.set(False)\n',
           '    def _close(self):\n'
           '        if self.reader_sequence is not None:\n'
           '            self.reader_sequence.stop()\n'
           '        self.batch_enabled.set(False)\n', 'close-driver')
    s=once(s,"                if event[0] == 'capture_auto':\n                    capture = event[1]\n                    if self.batch_enabled.get():\n                        self._batch_capture(capture)\n                        continue\n",
           "                if event[0] == 'sequence_status':\n"
           "                    if self.batch_enabled.get():\n"
           "                        self.status.set(event[1])\n"
           "                    continue\n"
           "                if event[0] == 'sequence_end':\n"
           "                    if self.batch_enabled.get():\n"
           "                        self._sequence_end(event[1])\n"
           "                    continue\n"
           "                if event[0] == 'sequence_error':\n"
           "                    if self.batch_enabled.get():\n"
           "                        self._sequence_end('중단 사유: ' + event[1])\n"
           "                    continue\n"
           "                if event[0] == 'sequence_capture':\n"
           "                    capture = event[1]\n"
           "                    if self.batch_enabled.get():\n"
           "                        self._batch_capture(capture)\n"
           "                    else:\n"
           "                        capture.image.close()\n"
           "                    continue\n"
           "                if event[0] == 'capture_auto':\n"
           "                    capture = event[1]\n"
           "                    if self.batch_enabled.get():\n"
           "                        capture.image.close()\n"
           "                        continue\n", 'poll-sequence-events')
    s=once(s,"                    if self.batch_enabled.get() and is_adobe_reader_title(capture.window_title):\n                        self._batch_capture(capture)\n                        continue\n",
           "                    if self.batch_enabled.get():\n"
           "                        capture.image.close()\n"
           "                        continue\n", 'manual-hotkey-during-seq')
    s=once(s,'                    self._batch_next_deferred()\n                    self.status.set(f"텍스트 인식 실패: {err}")\n',
           '                    if self.reader_sequence and self.batch_enabled.get():\n'
           '                        self.reader_sequence.confirm(False)\n'
           '                    self.status.set(f"텍스트 인식 실패: {err}")\n', 'ack-on-ocr-error')
    # Defensive reset if stale OCR job was replaced without successful completion.
    s+='\n# '+MANUAL_MARKER+'\n'
    ast.parse(s)
    return s


def main():
    folder=Path(os.environ.get('APPDATA',''))/'Microsoft'/'AddIns'/'vsc'/'매크로'/'SU_OCR'
    bundle=Path(__file__).resolve().parent
    app=folder/'app.py'
    py=folder/'.venv314'/'Scripts'/'python.exe'
    if not app.is_file() or not py.is_file():
        raise SystemExit(f'[중단] SU OCR 설치 폴더를 찾지 못했습니다: {folder}')
    old={}
    new={}
    files=['app.py','reader_sequence.py','test_reader_sequence.py']
    try:
        old={name: (folder/name).read_bytes() if (folder/name).is_file() else None for name in files}
        bom = old['app.py'].startswith(b'\xef\xbb\xbf')
        updated=transform(old['app.py'].decode('utf-8-sig'))
        new['app.py']=(b'\xef\xbb\xbf' if bom else b'')+updated.encode('utf8')
        for name in files[1:]:
            new[name]=(bundle/name).read_bytes()
        for name,data in new.items():
            ast.parse(data.decode('utf-8-sig'),filename=name)
    except Exception as exc:
        raise SystemExit(f'[중단] 선행 버전 확인·소스 검증 실패. 원본 변경 없음: {exc}')
    changed=[name for name in files if old[name]!=new[name]]
    if not changed:
        print('[확인] 직접 스크롤 보고서 OCR 메뉴 패치가 이미 적용돼 있습니다.')
        return
    backup=folder/('backup_before_auto_report_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    backup.mkdir()
    for name in files:
        if old[name] is not None:
            (backup/name).write_bytes(old[name])
    try:
        for name in changed:
            temp_file=folder/(name+'.suocr.tmp')
            temp_file.write_bytes(new[name])
            temp_file.replace(folder/name)
        for mod in ['test_reader_sequence','test_report_batch']:
            cmd=[str(py),'-X','utf8','-m','unittest',mod,'-v']
            proc=subprocess.run(cmd,cwd=str(folder),capture_output=True,text=True,timeout=75)
            print((proc.stderr or proc.stdout)[-3500:])
            if proc.returncode:
                raise RuntimeError(mod+' 테스트 실패: '+proc.stderr[-3000:])
    except Exception as exc:
        for name in changed:
            if old[name] is None:
                (folder/name).unlink(missing_ok=True)
            else:
                (folder/name).write_bytes(old[name])
        raise SystemExit('[복구 완료] 패치 실패로 원래 파일을 복원했습니다: '+str(exc))
    print('[완료] 메뉴(파일/보기/도구/도움말) + Acrobat 직접 스크롤 OCR 적용')
    print('[변경] 기존 추가 메뉴 행, 체크박스, 수정 반영 버튼 제거')
    print('[유지] Ctrl+V, Ctrl+Alt+O, 기존 모델, SU OCR V1 제목 및 이미지 OCR프로그램')
    print('[백업] '+str(backup))
    print('[실행] 기존 바탕화면 SU OCR V1 바로가기 또는 run_windows.bat')

if __name__=='__main__':
    main()
