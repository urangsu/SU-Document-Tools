"""User-confirmed handoff to an existing Windows Shell menu item."""
import sys
from .safety import ToolError

MENU_NAMES = {"ECM 올리기", "ECM 컨텐츠 등록", "ECM 콘텐츠 등록"}


def match_menu(verbs):
    matches = []
    for verb in verbs:
        label = (verb.Name or "").replace("&", "").strip().rstrip(".…").strip()
        if label in MENU_NAMES:
            matches.append((label, verb))
    return matches[0] if len(matches) == 1 else None


def registration_menu(path):
    if sys.platform != "win32":
        return None
    try:
        from win32com.client import Dispatch
        folder = Dispatch("Shell.Application").NameSpace(str(path.parent))
        item = folder.ParseName(path.name)
        if not item or not item.IsFileSystem or item.IsFolder:
            return None
        return match_menu(item.Verbs())
    except Exception:
        # Some products expose a custom menu only inside Explorer.
        return None


def invoke_menu(verb):
    try:
        verb.DoIt()
    except Exception as exc:
        raise ToolError("Windows 메뉴 실행을 확인하지 못했습니다. ECM에서 등록 상태를 확인하세요.") from exc
