"""Conservative label-based invoice candidate detection. Review is mandatory."""
from dataclasses import dataclass, asdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re
from .extract import rows, Span
from .safety import ToolError

LABELS={
 "approval_no":r"승인\s*번호|Approval\s*(?:No\.?|Number)",
 "issue_date":r"작성\s*일(?:자)?|발행\s*일(?:자)?|Issue\s*Date",
 "supplier_id":r"공급자\s*(?:사업자)?\s*등록\s*번호|Supplier\s*(?:Tax\s*)?ID",
 "buyer_id":r"공급받는\s*자\s*(?:사업자)?\s*등록\s*번호|Buyer\s*(?:Tax\s*)?ID",
 "supplier_name":r"공급자\s*상호|Supplier\s*Name",
 "buyer_name":r"공급받는\s*자\s*상호|Buyer\s*Name",
 "supply":r"공급가액|Supply\s*Amount",
 "tax":r"부가세|세액|VAT",
 "total":r"합계\s*금액|총\s*합계|Total\s*Amount",
}
NUM_RE=re.compile(r"^\s*[₩￦]?\s*(?:-?[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?|\([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?\))\s*(?:원)?\s*$")

@dataclass
class Field:
    name:str
    raw:str
    page:int
    box:tuple
    confidence:float|None
    source:str
    def json(self):return asdict(self)

def amount(value):
    if not NUM_RE.fullmatch(value):return None
    t=value.strip().replace("₩","").replace("￦","").replace("원","").replace(",","").strip()
    if t.startswith("("):t="-"+t[1:-1]
    try:return Decimal(t)
    except InvalidOperation:return None

def business_id_valid(raw):
    if not re.fullmatch(r"[0-9]{3}-?[0-9]{2}-?[0-9]{5}",raw):return False
    n=[int(x) for x in raw if x.isdigit()]
    weights=(1,3,7,1,3,7,1,3,5)
    s=sum(a*b for a,b in zip(n,weights))+(n[8]*5)//10
    return (10-s%10)%10==n[9]

def candidate(name, span, raw):
    return Field(name,raw.strip(),span.page,(span.x0,span.y0,span.x1,span.y1),span.confidence,span.source)

def recognize(spans):
    if not spans:raise ToolError("No extracted text.")
    fields={}; conflicts=[]; items=[]
    bypage={}
    for s in spans:bypage.setdefault(s.page,[]).append(s)
    for page, ss in sorted(bypage.items()):
        groups=rows(ss); table_cols=None
        # Identify label-only or label:value fields. If labels ambiguous, leave missing.
        for row in groups:
            text=" ".join(s.text for s in row)
            headers=[r"품목|Item",r"수량|Qty",r"단가|Unit Price",r"공급가액|Amount",r"세액|VAT"]
            if all(re.search(p,text,re.I) for p in headers):
                positions=[]
                for pattern in headers:
                    matches=[s for s in row if re.search(pattern,s.text,re.I)]
                    positions.append(matches[0].x0 if len(matches)==1 else None)
                if all(v is not None for v in positions) and len(set(positions))==5 and positions==sorted(positions):
                    table_cols=positions
                continue
            if table_cols is not None and not re.search(r"합계|총합계|Total|작성일|Issue Date",text,re.I):
                assigned=[[] for _ in range(5)]
                for s in row:
                    idx=min(range(5),key=lambda i:abs(s.x0-table_cols[i]))
                    assigned[idx].append(s)
                vals=[" ".join(x.text for x in col) for col in assigned]
                if vals[0] and all(amount(v) is not None for v in vals[1:]):
                    items.append({"page":page,"values":vals,"boxes":[[(x.x0,x.y0,x.x1,x.y1) for x in col] for col in assigned],
                                  "confidence":min((x.confidence for x in row if x.confidence is not None),default=None)})
                    continue
            if re.search(r"합계|총합계|Total",text,re.I):table_cols=None
            for name,pattern in LABELS.items():
                for j,s in enumerate(row):
                    m=re.fullmatch(r"\s*(?:"+pattern+r")\s*[:：]?\s*(.*?)\s*",s.text,re.I)
                    if not m:continue
                    value=m.group(1); owner=s
                    if not value and j+1<len(row):
                        owner=row[j+1];value=owner.text
                        if any(re.match(p,value,re.I) for p in LABELS.values()): continue
                    if not value:continue
                    f=candidate(name,owner,value)
                    if name in fields and fields[name].raw != f.raw:
                        conflicts.append((name,fields[name].raw,f.raw))
                    else:fields.setdefault(name,f)
    mandatory=("approval_no","issue_date","supplier_id","buyer_id","supply","tax","total")
    review=[]
    for k in mandatory:
        if k not in fields:review.append((k,"필수 값 미인식"))
    for k,f in fields.items():
        if f.confidence is not None and f.confidence<.85:review.append((k,"OCR 신뢰도 낮음"))
        if k.endswith("_id") and not business_id_valid(f.raw):review.append((k,"사업자번호 형식/검증번호 불일치"))
        if k=="issue_date":
            try:datetime.strptime(re.sub(r"[./]","-",f.raw),"%Y-%m-%d")
            except ValueError:review.append((k,"작성일 확인 필요"))
        if k in ("supply","tax","total") and amount(f.raw) is None:review.append((k,"금액 형식 확인 필요"))
    for k,a,b in conflicts:review.append((k,"복수 후보: "+a+" / "+b))
    vals={k:amount(fields[k].raw) if k in fields else None for k in ("supply","tax","total")}
    if all(v is not None for v in vals.values()) and vals["supply"]+vals["tax"]!=vals["total"]:
        review.append(("total","공급가액 + 세액 ≠ 합계"))
    if items:
        for k,i in (("supply",3),("tax",4)):
            line_total=sum((amount(t["values"][i]) for t in items),Decimal(0))
            if vals[k] is not None and line_total!=vals[k]:review.append((k,"품목 합계와 문서 금액 불일치"))
        for item in items:
            if item["confidence"] is not None and item["confidence"]<.85:review.append(("item","품목 OCR 신뢰도 낮음"))
    else:review.append(("item","품목 표 미검출/표 형식 확인 필요"))
    return {"fields":fields,"items":items,"review":review,"type":"tax_invoice_candidate" if len(fields)>=3 else "unclassified","validation":"REVIEW_REQUIRED" if review else "CHECKED_NOT_APPROVED"}
