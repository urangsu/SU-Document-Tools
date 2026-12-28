# -*- coding: utf-8 -*-
"""Safe, additive, rollback-capable SU OCR V1 report batch update.

The original installed app.py is patched in place (not replaced with stale
package sources) so prior keyboard, title and PDF fixes are preserved.
"""
from __future__ import annotations

import ast
from datetime import datetime
from pathlib import Path
import os
import shutil
import subprocess

from auto_refresh_base_patch import patch_app as patch_auto_app, patch_pdf, patch_window
from batch_patch_logic import patch_batch_app


def patched_reader(s: str) -> str:
    if '    def reset_seen(self)' in s:
        return s
    key = '    def stop(self) -> None:\n'
    if s.count(key) != 1:
        raise ValueError('Reader 자동 감지 소스 형식이 예상과 다릅니다.')
    extra = '''    def reset_seen(self) -> None:
        """Clear dedup state after an explicit report collection reset."""
        self._candidate = None
        self._candidate_count = 0
        self._last_submitted = None

'''
    return s.replace(key, extra + key, 1)


def check_candidate(paths: dict[str, bytes]) -> None:
    for name, data in paths.items():
        if not name.endswith('.py'):
            continue
        ast.parse(data.decode('utf-8-sig'), filename=name)


def update_sources(target: Path, bundle: Path):
    old = {}
    new = {}
    names = ('app.py','pdf_support.py','window_capture.py',
             'reader_auto_watch.py','report_batch.py','test_report_batch.py')
    for name in names:
        f=target / name
        old[name] = f.read_bytes() if f.is_file() else None
    for name, processor in [('app.py',lambda s:patch_batch_app(patch_auto_app(s))),
                            ('pdf_support.py',patch_pdf),
                            ('window_capture.py',patch_window)]:
        if old[name] is None:
            raise ValueError(f'필수 프로그램 파일이 없습니다: {name}')
        bom=old[name].startswith(b'\xef\xbb\xbf')
        s=old[name].decode('utf-8-sig')
        content=processor(s)
        new[name]=(b'\xef\xbb\xbf' if bom else b'')+content.encode('utf-8')
    watcher=old['reader_auto_watch.py']
    if watcher is None:
        watcher=(bundle/'reader_auto_watch.py').read_bytes()
    new['reader_auto_watch.py']=patched_reader(watcher.decode('utf-8-sig')).encode('utf-8')
    for name in ('report_batch.py','test_report_batch.py'):
        new[name]=(bundle/name).read_bytes()
    check_candidate(new)
    return old,new


def main() -> None:
    appdata=os.getenv('APPDATA')
    if not appdata:
        raise SystemExit('[실패] Windows APPDATA 경로가 없습니다.')
    folder=Path(appdata)/'Microsoft'/'AddIns'/'vsc'/'매크로'/'SU_OCR'
    bundle=Path(__file__).resolve().parent
    python_exe=folder/'.venv314'/'Scripts'/'python.exe'
    if not python_exe.is_file() or not (folder/'app.py').is_file():
        raise SystemExit(f'[실패] 현재 설치된 SU OCR을 찾지 못했습니다: {folder}')
    try:
        old,new=update_sources(folder,bundle)
    except Exception as exc:
        raise SystemExit(f'[중단] 버전 확인/문법 검사 실패. 원본 변경 없음: {exc}') from exc

    changed=[n for n in new if old[n]!=new[n]]
    if not changed:
        print('[확인] 보고서 연속 OCR 패치가 이미 적용되어 있습니다.')
        return
    backup=folder/('backup_before_report_batch_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    backup.mkdir(exist_ok=False)
    for n in old:
        if old[n] is not None:
            (backup/n).write_bytes(old[n])
    try:
        for name in changed:
            dst=folder/name
            tmp=folder/(name+'.report_batch.tmp')
            tmp.write_bytes(new[name])
            tmp.replace(dst)
        cmd=[str(python_exe),'-X','utf8','-m','unittest','test_report_batch','-v']
        proc=subprocess.run(cmd,cwd=str(folder),capture_output=True,text=True,timeout=60)
        if proc.returncode!=0:
            raise RuntimeError('회귀 테스트 실패:\n'+proc.stderr[-3500:]+ '\n'+proc.stdout[-1000:])
        # Optional existing auto refresh tests (if previously installed).
        if (folder/'test_auto_refresh.py').is_file():
            proc2=subprocess.run([str(python_exe),'-X','utf8','-m','unittest',
                                   'test_auto_refresh','-v'],cwd=str(folder),
                                   capture_output=True,text=True,timeout=60)
            if proc2.returncode!=0:
                raise RuntimeError('기존 Reader 자동 갱신 회귀 테스트 실패:\n'+proc2.stderr[-3500:])
        print(proc.stderr[-2400:] or proc.stdout[-2400:])
    except Exception as exc:
        for n in changed:
            dst=folder/n
            if old[n] is None:
                dst.unlink(missing_ok=True)
            else:
                dst.write_bytes(old[n])
        raise SystemExit(f'[실패] 원본 파일을 자동 복원했습니다: {exc}') from exc
    print('[완료] 보고서 연속 OCR: 화면 변경 자동 수집 / 중복 차단 / TXT·MD 누적 내보내기')
    print('[유지] 기존 SU OCR V1 창 제목, 내부 제목, Ctrl+V, Ctrl+Alt+O, 기존 OCR 모델')
    print('[백업] '+str(backup))
    print('[실행] 기존 SU OCR V1 바탕화면 바로가기 또는 run_windows.bat 사용')
    print('[주의] Acrobat에서 한 페이지 맞춤으로 한쪽씩 넘기고 수집 완료 안내를 확인하세요.')

if __name__=='__main__':
    main()
