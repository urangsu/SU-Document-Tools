import sys
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch
from su_document_tools import explorer, ecm


class ExplorerTests(unittest.TestCase):
    def test_classic_verb_install_and_remove(self):
        reg = MagicMock()
        key = reg.CreateKey.return_value.__enter__.return_value
        exe = Path("C:/회사 도구/pythonw.exe")
        with patch.dict(sys.modules, {"winreg": reg}), patch.object(
                explorer.sys, "executable", str(exe)), patch.object(
                Path, "is_file", return_value=True), patch.object(
                explorer.ctypes, "windll", create=True), patch.object(
                explorer, "enabled", return_value=True):
            explorer.configure(True)
            reg.CreateKey.assert_any_call(reg.HKEY_CURRENT_USER, explorer.KEY)
            reg.SetValueEx.assert_any_call(key, "MUIVerb", 0, reg.REG_SZ, explorer.LABEL)
            reg.SetValueEx.assert_any_call(key, "", 0, reg.REG_SZ,
                f'"{exe}" -I "{explorer.ENTRY}" --convert "%1"')
            explorer.configure(False)
            self.assertEqual([c.args[1] for c in reg.DeleteKey.call_args_list],
                             [explorer.KEY+r"\command", explorer.KEY])

    def test_rayful_caption(self):
        verb = MagicMock(Name=" ECM 컨텐츠 등록 ")
        self.assertEqual(ecm.match_menu([verb]), ("ECM 컨텐츠 등록",verb))
        verb.DoIt.assert_not_called()
