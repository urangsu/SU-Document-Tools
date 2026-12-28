"""Offline tests: report sequence, deduplication, document guard and export."""
import tempfile
from pathlib import Path
import unittest
from report_batch import ReportBatch

class ReportBatchTests(unittest.TestCase):
    def test_order_separators_finance_and_hanja(self):
        s = ReportBatch(start_page=3)
        a = s.add_page(b'one', '보고서.pdf - Adobe Acrobat Reader', '매출액 △35억원\n比 美 日 社 向', 'raw1')
        b = s.add_page(b'two', '보고서.pdf - Adobe Acrobat Reader', '영업이익 -5억원', 'raw2')
        self.assertEqual([p.page_label for p in s.pages], [3,4])
        self.assertEqual(a.sequence,1)
        self.assertIn('比 美 日 社 向',s.render())
        self.assertLess(s.render().find('[3쪽'), s.render().find('[4쪽'))
        self.assertIn('## 3쪽',s.render('md'))
    def test_duplicate_page_ignored_even_after_turn_back(self):
        s = ReportBatch()
        s.add_page(b'x', 'invoice.pdf - Adobe Acrobat Reader', 'A')
        s.add_page(b'y', 'invoice.pdf - Adobe Acrobat Reader', 'B')
        self.assertIsNone(s.add_page(b'x', 'invoice.pdf - Adobe Acrobat Reader', 'A again'))
        self.assertEqual(len(s.pages),2)
    def test_prevent_mixing_pdfs(self):
        s = ReportBatch()
        s.add_page(b'a','one.pdf - Adobe Acrobat Reader', 'a')
        with self.assertRaisesRegex(ValueError,'다른 PDF'):
            s.add_page(b'b','two.pdf - Adobe Acrobat Reader','b')
        self.assertEqual(len(s.pages),1)
    def test_export_encoding_and_revision(self):
        s=ReportBatch()
        s.add_page(b'a','report.pdf','오인식')
        s.revise_last('최종 교정 한자 社')
        with tempfile.TemporaryDirectory() as d:
            p=s.save(Path(d)/'보고서.txt')
            self.assertTrue(p.read_bytes().startswith(b'\xef\xbb\xbf'))
            self.assertIn('최종 교정',p.read_text(encoding='utf-8-sig'))
            md=s.save(Path(d)/'보고서.md')
            self.assertIn('## 1쪽',md.read_text(encoding='utf-8-sig'))
            self.assertNotIn('오인식',md.read_text(encoding='utf-8-sig'))
    def test_blank_page_marked_not_silent(self):
        s=ReportBatch();s.add_page(b'blank','foo.pdf', '', '')
        self.assertIn('텍스트 미검출',s.render())
    def test_clear_keeps_start_after_reset(self):
        s=ReportBatch(7)
        s.add_page(b'a','report.pdf','x')
        s.clear()
        s.set_start_page(2)
        s.add_page(b'b','other.pdf','y')
        self.assertEqual(s.pages[0].page_label,2)
    def test_invalid_number_or_format(self):
        for n in [0,-1,100000]:
            with self.assertRaises(ValueError):ReportBatch(n)
        s=ReportBatch();s.add_page(b'k','foo.pdf','txt')
        with self.assertRaises(ValueError):s.render('docx')
    def test_not_allowed_export_empty(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):ReportBatch().save(Path(d)/'test.txt')

if __name__=='__main__':unittest.main()
