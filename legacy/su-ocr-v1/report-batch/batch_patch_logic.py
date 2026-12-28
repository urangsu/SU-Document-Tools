"""Pure text patch for SU OCR V1's additive report-collection mode.

Deliberately patches only stable anchors and refuses uncertain installs.
"""
from __future__ import annotations
import ast

def once(s, old, new, key):
    count = s.count(old)
    if count != 1:
        raise ValueError(f'{key}: 소스 위치 불일치 ({count}회). 설치 파일은 변경하지 않았습니다.')
    return s.replace(old, new, 1)


def patch_batch_app(s: str) -> str:
    if 'SU_OCR_BATCH_REPORT_V1' in s:
        return s
    if 'PDF_AUTO_WATCH_V1' not in s:
        raise ValueError('선행 PDF 자동 감지 코드가 없습니다. 통합 설치 루틴이 누락됐습니다.')
    s = once(s,
        'from reader_auto_watch import ReaderAutoWatcher\n',
        'from reader_auto_watch import ReaderAutoWatcher, is_adobe_reader_title, visual_fingerprint\n'
        'from report_batch import ReportBatch\n', 'batch-import')
    s = once(s,
        '        self.auto_pdf_refresh = tk.BooleanVar(value=False)\n',
        '        self.auto_pdf_refresh = tk.BooleanVar(value=False)\n'
        '        self.batch_enabled = tk.BooleanVar(value=False)\n'
        '        self.batch_start_page = tk.StringVar(value="1")\n'
        '        self.batch_count = tk.StringVar(value="수집 0쪽")\n'
        '        self.batch_store = ReportBatch()\n'
        '        self.batch_pending = None\n'
        '        self.batch_deferred = None\n'
        '        self.batch_owns_watcher = False\n', 'batch-state')
    s = once(s,
        '        panes = tk.PanedWindow(self.root, orient="horizontal", borderwidth=0, sashwidth=7,\n',
        '        # SU_OCR_BATCH_REPORT_V1: optional page-by-page collection of visible Reader screens.\n'
        '        reportbar = tk.Frame(self.root, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)\n'
        '        reportbar.pack(fill="x", padx=16, pady=(0, 8))\n'
        '        reporttop = tk.Frame(reportbar, bg=WHITE)\n'
        '        reporttop.pack(fill="x", padx=8, pady=(3, 0))\n'
        '        reportbuttons = tk.Frame(reportbar, bg=WHITE)\n'
        '        reportbuttons.pack(fill="x", padx=8, pady=(0, 3))\n'
        '        tk.Checkbutton(reporttop, text="보고서 연속 OCR (페이지 넘기면 자동 누적)",\n'
        '                       variable=self.batch_enabled, command=self._batch_toggle,\n'
        '                       bg=WHITE, fg=INK, font=(FONT, 9, "bold"),\n'
        '                       activebackground=WHITE, selectcolor=WHITE).pack(side="left", padx=(12, 8), pady=5)\n'
        '        tk.Label(reporttop, text="시작 쪽", bg=WHITE, fg=MUTED, font=(FONT,9)).pack(side="left")\n'
        '        self.batch_start_spin = tk.Spinbox(reporttop, from_=1, to=99999, width=5,\n'
        '                                          textvariable=self.batch_start_page,\n'
        '                                          font=(FONT,9))\n'
        '        self.batch_start_spin.pack(side="left", padx=(3, 6))\n'
        '        tk.Label(reporttop, textvariable=self.batch_count, bg=WHITE, fg=INK,\n'
        '                 font=(FONT,9,"bold")).pack(side="left", padx=(0,6))\n'
        '        Action(reportbuttons, "모음 보기", self._batch_preview, compact=True).pack(side="left", padx=2)\n'
        '        Action(reportbuttons, "수정 반영", self._batch_revise, compact=True).pack(side="left", padx=2)\n'
        '        Action(reportbuttons, "TXT·MD 저장", self._batch_save, compact=True, accent=True).pack(side="left", padx=2)\n'
        '        Action(reportbuttons, "초기화", self._batch_clear, compact=True).pack(side="left", padx=2)\n'
        '        panes = tk.PanedWindow(self.root, orient="horizontal", borderwidth=0, sashwidth=7,\n', 'batch-ui')
    s = once(s,
        '    def _toggle_pdf_auto_refresh(self):\n',
        '''    def _batch_toggle(self):
        """Start/pause visible-page accumulation; Reader navigation stays manual."""
        if self.batch_enabled.get():
            try:
                if not self.batch_store.pages:
                    self.batch_store.set_start_page(int(self.batch_start_page.get()))
            except (ValueError, TypeError) as exc:
                self.batch_enabled.set(False)
                messagebox.showwarning('보고서 연속 OCR', str(exc), parent=self.root)
                return
            if not self.auto_pdf_refresh.get():
                self.auto_pdf_refresh.set(True)
                self._toggle_pdf_auto_refresh()
                self.batch_owns_watcher = True
            self.status.set('보고서 수집 ON · Acrobat에서 한 페이지 맞춤으로 표시하고, 한 쪽씩 넘긴 뒤 수집 완료를 확인하세요.')
        else:
            if self.batch_owns_watcher and self.auto_pdf_refresh.get():
                self.auto_pdf_refresh.set(False)
                self._toggle_pdf_auto_refresh()
            self.batch_owns_watcher = False
            self.status.set(f'보고서 수집 일시정지 · {len(self.batch_store.pages)}쪽 보존 · 모음 보기/저장 가능')

    def _batch_capture(self, capture):
        """Consume one Reader window screenshot without ever opening its PDF."""
        title = capture.window_title
        if not is_adobe_reader_title(title):
            capture.image.close()
            self.status.set('보고서 수집: Adobe Acrobat Reader 화면에서만 수집합니다.')
            return
        if not self.batch_store.validate_document(title):
            capture.image.close()
            self.status.set('다른 PDF 감지 · 이전 보고서를 저장한 후 초기화하세요.')
            return
        fp = visual_fingerprint(capture.image, title)
        if self.batch_store.has_page(fp) or (self.batch_pending and self.batch_pending['fingerprint'] == fp):
            capture.image.close()
            self.status.set(f'이미 수집한 페이지입니다 · {len(self.batch_store.pages)}쪽 유지')
            return
        if self.busy or self.batch_pending is not None:
            if self.batch_deferred is None:
                self.batch_deferred = capture
                self.status.set('이전 페이지 OCR 완료 후 화면 1장을 이어서 처리합니다. 페이지를 더 넘기지 마세요.')
            else:
                capture.image.close()
                self.status.set('대기 중인 페이지가 있습니다. 수집 완료 안내 후 다음 쪽으로 넘기세요.')
            return
        self.pdf_path = None
        self.pdf_native_result = None
        self.pdf_nav.pack_forget()
        self._put_image(capture.image, '보고서 연속 OCR · ' + title)
        self.batch_pending = {'job': self.job_id, 'fingerprint': fp, 'title': title}

    def _batch_finish_page(self, job, raw_text):
        pending = self.batch_pending
        if not pending or pending['job'] != job:
            return
        self.batch_pending = None
        if not self.batch_store.pages:
            try:
                self.batch_store.set_start_page(int(self.batch_start_page.get()))
            except ValueError:
                self.batch_store.set_start_page(1)
        try:
            page = self.batch_store.add_page(pending['fingerprint'], pending['title'],
                                             self.editor.get('1.0', 'end-1c'), raw_text)
        except ValueError as exc:
            self.status.set(f'보고서 수집 중단: {exc}')
            return
        self.batch_count.set(f'수집 {len(self.batch_store.pages)}쪽')
        self.batch_start_spin.config(state='disabled')
        if page:
            self.status.set(f'보고서 {page.page_label}쪽 수집 완료 · 총 {len(self.batch_store.pages)}쪽 · 다음 페이지를 넘기세요.')
        self._batch_next_deferred()

    def _batch_next_deferred(self):
        deferred = self.batch_deferred
        self.batch_deferred = None
        if deferred is None:
            return
        if self.batch_enabled.get():
            self.root.after(100, lambda: self._batch_capture(deferred))
        else:
            deferred.image.close()

    def _batch_preview(self):
        content = self.batch_store.render('txt')
        if not content:
            messagebox.showinfo('보고서 OCR', '아직 수집한 페이지가 없습니다.', parent=self.root)
            return
        popup = tk.Toplevel(self.root)
        popup.title('보고서 전체 OCR · 페이지별 모음')
        popup.geometry('800x660')
        editor = tk.Text(popup, wrap='word', font=(FONT,10), undo=False)
        editor.pack(fill='both', expand=True, padx=12, pady=12)
        editor.insert('1.0', content)
        editor.config(state='disabled')
        Action(popup, 'TXT·MD 저장', self._batch_save, accent=True, compact=True).pack(pady=(0,10))

    def _batch_revise(self):
        if self.batch_pending:
            messagebox.showwarning('수정 반영', 'OCR 처리가 끝난 뒤 수정하세요.', parent=self.root)
            return
        try:
            page = self.batch_store.revise_last(self.editor.get('1.0','end-1c'))
        except ValueError as exc:
            messagebox.showwarning('수정 반영', str(exc), parent=self.root)
            return
        self.status.set(f'마지막 수집 페이지 {page.page_label}쪽에 편집 내용을 반영했습니다.')

    def _batch_save(self):
        if not self.batch_store.pages:
            messagebox.showinfo('보고서 저장', '아직 수집한 페이지가 없습니다.', parent=self.root)
            return
        destination = filedialog.asksaveasfilename(
            title='연속 OCR 보고서 저장',
            initialfile='SU_OCR_보고서.txt',
            defaultextension='.txt',
            filetypes=[('텍스트 파일 (페이지 구분)','*.txt'),('Markdown 문서','*.md')],
            parent=self.root)
        if not destination:
            return
        try:
            output = self.batch_store.save(destination)
            self.status.set(f'보고서 {len(self.batch_store.pages)}쪽 저장 완료 · {output}')
        except (OSError, ValueError) as exc:
            messagebox.showerror('보고서 저장 실패', str(exc), parent=self.root)

    def _batch_clear(self):
        if self.batch_pending or self.busy:
            messagebox.showwarning('수집 초기화', '현재 인식 중인 페이지가 끝난 뒤 초기화하세요.', parent=self.root)
            return
        if self.batch_store.pages and not messagebox.askyesno('보고서 초기화',
                f'수집한 {len(self.batch_store.pages)}쪽을 모두 지웁니다.\\n저장하지 않은 텍스트는 복구할 수 없습니다. 계속할까요?',
                parent=self.root):
            return
        if self.batch_deferred:
            self.batch_deferred.image.close()
            self.batch_deferred = None
        self.batch_store.clear()
        self.batch_count.set('수집 0쪽')
        self.batch_start_spin.config(state='normal')
        self.status.set('보고서 모음 초기화 · Adobe Reader에서 첫 페이지부터 다시 진행하세요.')
        # The watcher remembers its last hash. Re-start it so the same visible
        # page can be intentionally captured after a deliberate reset.
        if self.reader_auto_watch is not None:
            self.reader_auto_watch.reset_seen()

    def _toggle_pdf_auto_refresh(self):
''', 'batch-methods')
    s = once(s,
        "    def _close(self):\n        self.auto_pdf_refresh.set(False)\n",
        "    def _close(self):\n        self.batch_enabled.set(False)\n"
        "        if self.batch_deferred is not None:\n"
        "            self.batch_deferred.image.close()\n"
        "            self.batch_deferred = None\n"
        "        self.auto_pdf_refresh.set(False)\n", 'batch-close')
    s = once(s,
        '    def _put_image(self, image, name, native_result=None):\n        self.job_id += 1\n',
        '    def _put_image(self, image, name, native_result=None):\n'
        '        self.batch_pending = None  # New unrelated input cancels stale report page job.\n'
        '        self.job_id += 1\n', 'batch-invalidate')
    s = once(s,
        '        this_job = self.job_id\n        self.words = []\n',
        '        this_job = self.job_id\n'
        '        if self.batch_pending is not None:\n'
        '            self.batch_pending["job"] = this_job\n'
        '        self.words = []\n', 'batch-job-update')
    s = once(s,
        "                if event[0] == 'capture_auto':\n                    capture = event[1]\n",
        "                if event[0] == 'capture_auto':\n"
        "                    capture = event[1]\n"
        "                    if self.batch_enabled.get():\n"
        "                        self._batch_capture(capture)\n"
        "                        continue\n", 'batch-auto-capture')
    s = once(s,
        "                if event[0] == 'capture':\n                    capture = event[1]\n",
        "                if event[0] == 'capture':\n"
        "                    capture = event[1]\n"
        "                    if self.batch_enabled.get() and is_adobe_reader_title(capture.window_title):\n"
        "                        self._batch_capture(capture)\n"
        "                        continue\n", 'batch-manual-capture')
    s = once(s,
        '                if job != self.job_id:\n                    continue\n                self._set_busy(False)\n',
        '                if job != self.job_id:\n'
        '                    if self.batch_pending and self.batch_pending["job"] == job:\n'
        '                        self.batch_pending = None\n'
        '                    continue\n'
        '                self._set_busy(False)\n', 'batch-poll-job')
    s = once(s,
        '                if err:\n                    self.status.set(f"텍스트 인식 실패: {err}")\n',
        '                if err:\n'
        '                    if self.batch_pending and self.batch_pending["job"] == job:\n'
        '                        self.batch_pending = None\n'
        '                    self._batch_next_deferred()\n'
        '                    self.status.set(f"텍스트 인식 실패: {err}")\n', 'batch-poll-error')
    s = once(s,
        '                    self._refresh_normalized()\n                    self.counter.configure(text=f"{len(txt):,}자")\n',
        '                    self._refresh_normalized()\n'
        '                    was_report_page = bool(self.batch_pending and self.batch_pending["job"] == job)\n'
        '                    self._batch_finish_page(job, txt)\n'
        '                    self.counter.configure(text=f"{len(txt):,}자")\n', 'batch-poll-commit')
    # The existing completion status would overwrite "N쪽 수집 완료".
    s = once(s,
        '                    self.status.set((warning + " · " if warning else "") + f"추출 완료 · {len(txt):,}자{note}")\n',
        '                    if not was_report_page:\n'
        '                        self.status.set((warning + " · " if warning else "") + f"추출 완료 · {len(txt):,}자{note}")\n', 'batch-poll-status')
    ast.parse(s)
    return s
