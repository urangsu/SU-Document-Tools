import tempfile,unittest
from pathlib import Path
from decimal import Decimal
from openpyxl import load_workbook
from su_document_tools.extract import Span
from su_document_tools.invoice import recognize,amount,business_id_valid
from su_document_tools.workbook import export_workbook


def span(p,t,x,y,c=.99,w=45):return Span(p,t,x,y,x+w,y+10,c,'synthetic')

def invoice(p,approval,base=1000,header_noise=False):
    entries=[('승인번호: '+approval,0,0),('작성일: 2026-12-28',350,0),('공급자',0,25),('공급받는자',350,25),
      ('등록번호',0,49),('120-00-00003',110,49),('등록번호',350,49),('130-00-00001',470,49),
      ('상호',0,74),('가상 공급',110,74),('상호',350,74),('가상 구매',470,74),
      ('눔묘' if header_noise else '품목',0,100),('을' if header_noise else '수량',100,100),('단가',200,100),('공급가액',300,100),('Ho' if header_noise else '세액',400,100),
      ('가상 품목',0,130),('1',100,130),(str(base),200,130),(str(base),300,130),(str(base//10),400,130),
      ('공급가액: '+str(base),0,160),('세액: '+str(base//10),0,190),('합계금액: '+str(base+base//10),0,220)]
    return [span(p,t,x,y,.27 if t=='을' else .99) for t,x,y in entries]

class AccountingOCR(unittest.TestCase):
    def test_strict_financial_amount(self):
        self.assertEqual(amount('￦1,234,567.89'),Decimal('1234567.89'))
        self.assertEqual(amount('(1,000.50)'),Decimal('-1000.50'))
        self.assertEqual(amount('−100.00'),Decimal('-100.00'))
        for raw in ('1234,567','1,23,456','1O0','1.2.3','1,000-','l00','1, 000'):
            self.assertIsNone(amount(raw),raw)
        self.assertTrue(business_id_valid('120-00-00003'))
        self.assertFalse(business_id_valid('130-00-00001'))
    def test_role_header_and_numbers(self):
        result=recognize(invoice(1,'SYNTH-A',1000,True))
        self.assertEqual(result['fields']['supplier_id'].raw,'120-00-00003')
        self.assertEqual(result['fields']['buyer_id'].raw,'130-00-00001')
        self.assertEqual(result['fields']['supplier_name'].raw,'가상 공급')
        self.assertEqual(result['fields']['supply'].raw,'1000')
        self.assertEqual(len(result['items']),1)
        self.assertTrue(any('표 제목 인식 불확실' in reason for k,reason in result['review']))
        self.assertTrue(any(k=='buyer_id' and '검증번호' in reason for k,reason in result['review']))
    def test_prefer_typed_amount_keep_conflict(self):
        spans=invoice(1,'SYNTH-A')+[span(1,'공급가액: 1O00',0,245)]
        result=recognize(spans)
        self.assertEqual(result['fields']['supply'].raw,'1000')
        self.assertTrue(any(k=='supply' and '복수 후보' in reason for k,reason in result['review']))
        self.assertEqual({f.raw for f in result['candidates']['supply']},{'1000','1O00'})
    def test_multiple_invoices_and_unassigned_pages(self):
        spans=invoice(1,'SYNTH-A',1000)+invoice(2,'SYNTH-B',5000)+[span(3,'연결 확인 필요',0,0)]
        r=recognize(spans)
        self.assertEqual(r['type'],'multiple_invoice_candidates')
        self.assertEqual(r['fields'],{})
        self.assertEqual([d['document_id'] for d in r['documents']],['SYNTH-A','SYNTH-B','P003-UNASSIGNED'])
        self.assertEqual(r['documents'][0]['fields']['total'].raw,'1100')
        self.assertEqual(r['documents'][1]['fields']['total'].raw,'5500')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'output.xlsx';export_workbook(spans,p,'synthetic.pdf');w=load_workbook(p)
            values=list(w['세금계산서'].values)
            self.assertEqual(values[1][0],'SYNTH-A');self.assertEqual(values[2][0],'SYNTH-B')
            self.assertEqual(values[1][8],'1100');self.assertEqual(values[2][8],'5500')
            self.assertIn('후보비교',w.sheetnames);self.assertIn('P003',w.sheetnames)
            self.assertEqual(w['품목'].max_row,3)
    def test_mixed_single_page_not_exported_as_one_invoice(self):
        spans=invoice(1,'SYNTH-A')+[span(1,'승인번호: SYNTH-B',0,300)]
        r=recognize(spans)
        self.assertEqual(r['documents'][0]['type'],'ambiguous_page_review')
        self.assertFalse(r['documents'][0]['fields']);self.assertFalse(r['documents'][0]['items'])
        self.assertTrue(r['documents'][0]['candidates'])
    def test_same_approval_groups_pages(self):
        spans=invoice(1,'SYNTH-A')+[span(2,'승인번호: SYNTH-A',0,0)]+invoice(3,'SYNTH-B',5000)
        r=recognize(spans)
        self.assertEqual(r['documents'][0]['pages'],[1,2]);self.assertEqual(r['documents'][1]['pages'],[3])

if __name__=='__main__':unittest.main()
