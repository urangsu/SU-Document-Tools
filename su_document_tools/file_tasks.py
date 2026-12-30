"""Explicitly selected files only. Preflight every destination before renaming."""
from pathlib import Path
from datetime import date
import os
from .results import next_result
from .safety import ToolError, atomic_output


def plan(files, prefix, suffix, sequence):
    result = []
    for i, old in enumerate(files, 1):
        if not old.is_file() or old.is_symlink():
            raise ToolError("일반 파일만 선택하세요.")
        stem = prefix + old.stem + suffix + (f"_{i:03}" if sequence else "")
        name = stem + old.suffix
        if any(c in name for c in '\\/:*?"<>|') or any(ord(c)<32 for c in name) or name.endswith((" ", ".")):
            raise ToolError("파일명에 사용할 수 없는 문자가 있습니다.")
        new = old.with_name(name)
        if old == new:
            continue
        if new.is_reserved() or new.exists() or new.is_symlink() or any(new==dst for _,dst in result):
            raise ToolError("사용할 수 없거나 이미 존재하는 이름입니다 · "+name)
        result.append((old,new))
    return result


def apply_rename(pairs):
    if os.name != "nt":
        raise ToolError("일괄 변경은 Windows 전용입니다.")
    done = []
    try:
        for src,dst in pairs:
            if src.is_symlink() or not src.is_file():
                raise ToolError("대상 파일이 변경되었습니다.")
            src.rename(dst) # Windows rejects an existing destination
            done.append((src,dst))
    except (OSError,ToolError) as exc:
        failed=[]
        for src,dst in reversed(done):
            try: dst.rename(src)
            except OSError: failed.append(dst.name)
        if failed:
            raise ToolError("이름 복구가 필요한 파일 · "+", ".join(failed)) from exc
        raise


def export_list(files, dst):
    from openpyxl import Workbook
    book=Workbook()
    sheet=book.active
    sheet.title="파일 목록"
    sheet.append(["번호","파일명","확장자","크기 (byte)","폴더"])
    for i,path in enumerate(files,1):
        sheet.append([i,path.name,path.suffix,path.stat().st_size,str(path.parent)])
        for column in (2,3,5):
            sheet.cell(i+1,column).data_type="s"
    sheet.freeze_panes="A2"
    sheet.auto_filter.ref=sheet.dimensions
    for column,width in zip("ABCDE",(8,40,12,18,66)):
        sheet.column_dimensions[column].width=width
    with atomic_output(dst) as tmp:
        book.save(tmp)


def page(owner,button):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QApplication,QListWidget,QLineEdit,QCheckBox,
        QMessageBox,QWidget,QVBoxLayout,QHBoxLayout,QLabel)
    page=QWidget()
    layout=QVBoxLayout(page)
    title=QLabel("파일 관리")
    title.setObjectName("h1")
    layout.addWidget(title)
    listing=QListWidget()
    def refresh():
        listing.clear()
        listing.addItems([str(p) for p in owner.sources])
    owner.refresh_files=refresh
    def clip(paths):
        items=owner.require()
        QApplication.clipboard().setText("\n".join(str(p) if paths else p.name for p in items))
        owner.footer.setText(f"{len(items)}개 복사 완료")
    def export():
        files=owner.require()
        target=files[0].with_name("파일목록_"+date.today().strftime("%Y%m%d"))
        dst=owner.auto_result(target,"",".xlsx") if owner.output_rule else next_result(target,("SameFolder",""),"",".xlsx",set())
        owner.submit_output(dst,"파일 목록",lambda:export_list(files,dst))
    bar=QHBoxLayout()
    for text,fn in [("파일 선택",owner.pick),("파일명 복사",lambda:clip(False)),("경로 복사",lambda:clip(True)),("목록 → Excel",export)]:
        bar.addWidget(button(text,lambda checked=False,f=fn:owner.safety_call(f)))
    layout.addLayout(bar)
    layout.addWidget(listing,1)
    layout.addWidget(QLabel("일괄 이름 변경 · 위 목록 전체에 적용됩니다."))
    controls=QHBoxLayout()
    prefix,suffix=QLineEdit(),QLineEdit()
    prefix.setPlaceholderText("앞에 붙일 문구")
    suffix.setPlaceholderText("뒤에 붙일 문구")
    numbering=QCheckBox("순번 _001")
    def rename():
        files=owner.require()
        pairs=plan(files,prefix.text(),suffix.text(),numbering.isChecked())
        if not pairs:raise ToolError("문구를 입력하거나 순번을 선택하세요.")
        confirm=QMessageBox(owner)
        confirm.setWindowTitle("파일명 변경 확인")
        confirm.setTextFormat(Qt.PlainText)
        confirm.setText(f"원본 {len(pairs)}개의 이름을 변경할까요?\n"+"\n".join(a.name+" → "+b.name for a,b in pairs[:5]))
        confirm.setDetailedText("\n".join(str(a)+" → "+b.name for a,b in pairs))
        confirm.setStandardButtons(QMessageBox.Yes|QMessageBox.Cancel)
        confirm.setDefaultButton(QMessageBox.Cancel)
        if confirm.exec()!=QMessageBox.Yes:return
        apply_rename(pairs)
        mapping=dict(pairs)
        owner.replace_files([mapping.get(p,p) for p in files])
    for w in [prefix,suffix,numbering,button("미리보기 후 변경",lambda:owner.safety_call(rename))]:
        controls.addWidget(w)
    layout.addLayout(controls)
    return page
