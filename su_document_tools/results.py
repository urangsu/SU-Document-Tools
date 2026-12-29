"""Resolve the desktop output rule at submission time. No document cache."""
from pathlib import Path
from .safety import ToolError


def result_folder(source, rule):
    mode, name = rule
    parent = Path(source).absolute().parent
    if mode == "CustomFolder":
        folder = Path(name)
        if not folder.is_absolute() or not folder.is_dir():
            raise ToolError("지정한 결과 폴더를 확인하세요.")
    elif mode == "Subfolder":
        if not name.strip() or Path(name).name != name or name in (".", "..") or any(c in name for c in '/\\:'):
            raise ToolError("결과 하위 폴더 이름을 확인하세요.")
        folder = parent / name
        if folder.is_symlink() or folder.is_junction():
            raise ToolError("결과 폴더로 연결 경로를 사용할 수 없습니다.")
        folder.mkdir(exist_ok=True)
    elif mode == "SameFolder":
        folder = parent
    else:
        raise ToolError("저장 위치 설정을 확인하세요.")
    return folder


def next_result(source, rule, suffix, extension, pending):
    folder = result_folder(source, rule)
    stem = Path(source).stem + suffix
    for number in range(1,10001):
        name = stem if number == 1 else f"{stem} ({number})"
        path = folder / (name + extension)
        if path not in pending and not path.exists() and not path.is_symlink():
            return path
    raise ToolError("결과 파일 이름이 너무 많이 중복됩니다.")
