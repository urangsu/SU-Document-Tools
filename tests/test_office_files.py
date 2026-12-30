import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from su_document_tools.file_tasks import plan,apply_rename,export_list
from su_document_tools.safety import ToolError
from openpyxl import load_workbook
import os

class FileTasks(unittest.TestCase):
    def test_list_preserves_literal_names(self):
        with TemporaryDirectory() as tmp:
            src=Path(tmp)/"=123.txt"
            src.touch()
            dst=src.with_suffix(".xlsx")
            export_list([src],dst)
            book=load_workbook(dst)
            self.assertEqual(book.active["B2"].data_type,"s")
            book.close()

    @unittest.skipUnless(os.name=="nt","Windows rename")
    def test_rename_rollback(self):
        with TemporaryDirectory() as tmp:
            paths=[Path(tmp)/n for n in ("a.txt","b.txt")]
            for p in paths:p.touch()
            pairs=plan(paths,"SU_","",True)
            pairs[1][1].touch()
            with self.assertRaises(OSError):apply_rename(pairs)
            self.assertTrue(all(p.exists() for p in paths))
            with self.assertRaises(ToolError):plan(paths,"SU_","",True)
