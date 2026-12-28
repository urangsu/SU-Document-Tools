"""Conservative invoice candidates with coordinate evidence; never approved automatically."""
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
_NUMBER=r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?"
NUM_RE=re.compile(r"^\s*[₩￦]?\s*(?:[+−-]?"+_NUMBER+r"|\("+_NUMBER+r"\))\s*(?:원)?\s*$")
ID_RE=re.compile(r"[0-9]{3}-?[0-9]{2}-?[0-9]{5}")
TABLE_HEADERS=(r"품목|Item",r"수량|Qty",r"단가|Unit\s*Price",r"공급가액|Amount",r"세액|VAT")
ROLE_MARKERS={"supplier":r"공급\s*자|Supplier", "buyer":r"공급\s*받는\s*자|Buyer"}
ROLE_FIELDS={"id":r"(?:사업자\s*)?등록\s*번호|(?:Tax\s*)?ID", "name":r"상호|Name"}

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
    t=t.replace("−","-")
    try:return Decimal(t)
    except InvalidOperation:return None

def business_id_valid(raw):
    if not ID_RE.fullmatch(raw):return False
    n=[int(x) for x in raw if x.isdigit()]
    weights=(1,3,7,1,3,7,1,3,5)
    s=sum(a*b for a,b in zip(n,weights))+(n[8]*5)//10
    return (10-s%10)%10==n[9]

def candidate(name,span,raw,label=None):
    confidence=[s.confidence for s in (span,label) if s is not None and s.confidence is not None]
    return Field(name,raw.strip(),span.page,(span.x0,span.y0,span.x1,span.y1),min(confidence) if confidence else None,span.source)

def _label_value(row,index,pattern,right=None):
    span=row[index]
    m=re.fullmatch(r"\s*(?:"+pattern+r")\s*[:：]?\s*(.*?)\s*",span.text,re.I)
    if not m:return None
    raw=m.group(1);owner=span
    if not raw and index+1<len(row):
        owner=row[index+1]
        if right is not None and owner.x0>=right:return None
        raw=owner.text
        if any(re.match(p,raw,re.I) for p in (*LABELS.values(),*ROLE_FIELDS.values(),*ROLE_MARKERS.values())):return None
    return (owner,raw,span) if raw else None

def _typed(name,raw):
    if name in ("supply","tax","total"):return amount(raw) is not None
    if name.endswith("_id"):return bool(ID_RE.fullmatch(raw))
    if name=="issue_date":
        try:datetime.strptime(re.sub(r"[./]","-",raw),"%Y-%m-%d");return True
        except ValueError:return False
    return bool(raw.strip())

def _table_header(row):
    # Five separate boxes plus two specific anchors are enough for a REVIEW candidate,
    # not confirmation. Never infer a column from label text alone if geometry differs.
    if len(row)!=5:return None
    matches=[bool(re.fullmatch(p,s.text.strip(),re.I)) for p,s in zip(TABLE_HEADERS,row)]
    if all(matches):return [s.x0 for s in row],False
    if matches[2] and matches[3]:return [s.x0 for s in row],True
    return None

def _single(spans,group_id=""):
    candidates={};items=[];review=[];bypage={}
    def add(name,found):
        if found:
            owner,raw,label=found
            f=candidate(name,owner,raw,label)
            candidates.setdefault(name,[]).append(f)
    for s in spans:bypage.setdefault(s.page,[]).append(s)
    for page,ss in sorted(bypage.items()):
        table_cols=None;role_anchors=None
        for row in rows(ss):
            text=" ".join(s.text for s in row)
            header=_table_header(row)
            if header:
                table_cols,uncertain=header;role_anchors=None
                if uncertain:review.append(("item",f"P{page}: 일부 표 제목 인식 불확실; 열 위치 기준 후보만 추출"))
                continue
            # Do not let a summary label in the item table be misread as a table entry.
            footer=bool(re.search(r"합계|Total|작성일|Issue\s*Date",text,re.I)) or any(
                (found:=_label_value(row,j,LABELS[k])) and amount(found[1]) is not None
                for j,s in enumerate(row) for k in ("supply","tax","total"))
            if table_cols is not None and not footer:
                buckets=[[] for _ in range(5)]
                for s in row:
                    idx=min(range(5),key=lambda i:abs(s.x0-table_cols[i]))
                    buckets[idx].append(s)
                vals=[" ".join(x.text for x in col) for col in buckets]
                if vals[0] and all(amount(v) is not None for v in vals[1:]):
                    items.append({"page":page,"values":vals,"boxes":[[(x.x0,x.y0,x.x1,x.y1) for x in col] for col in buckets],
                        "confidence":min((x.confidence for x in row if x.confidence is not None),default=None)})
                    continue
                if len(row)>=3:review.append(("item",f"P{page}: 표 행 후보 미인식/불완전 (원본좌표 확인)"))
                continue
            if footer:table_cols=None
            markers={role:[s for s in row if re.fullmatch(p,s.text.strip(),re.I)] for role,p in ROLE_MARKERS.items()}
            if all(len(ss)==1 for ss in markers.values()) and markers['supplier'][0].x0!=markers['buyer'][0].x0:
                role_anchors=sorted((ss[0].x0,role) for role,ss in markers.items())
                continue
            if role_anchors:
                for i,(left,role) in enumerate(role_anchors):
                    right=role_anchors[i+1][0]-max(5,(role_anchors[i+1][0]-left)*.05) if i+1<len(role_anchors) else float('inf')
                    for j,s in enumerate(row):
                        if left-20<=s.x0<right:
                            for key,pattern in ROLE_FIELDS.items():add(role+"_"+key,_label_value(row,j,pattern,right))
            for name,pattern in LABELS.items():
                for j,s in enumerate(row):add(name,_label_value(row,j,pattern))
    fields={}
    for k,options in candidates.items():
        # A malformed adjacent heading must not pre-empt a later well-typed amount.
        # Keep every conflicting candidate in review; no character correction.
        fields[k]=max(options,key=lambda f:(_typed(k,f.raw), f.confidence if f.confidence is not None else 1.0))
        distinct=list(dict.fromkeys(f.raw for f in options))
        if len(distinct)>1:review.append((k,"복수 후보: "+" / ".join(distinct)))
    mandatory=("approval_no","issue_date","supplier_id","buyer_id","supply","tax","total")
    for k in mandatory:
        if k not in fields:review.append((k,"필수 값 미인식"))
    for k,f in fields.items():
        if f.confidence is not None and f.confidence<.85:review.append((k,"OCR 신뢰도 낮음"))
        if k.endswith("_id") and not business_id_valid(f.raw):review.append((k,"사업자번호 형식/검증번호 불일치"))
        if k=="issue_date" and not _typed(k,f.raw):review.append((k,"작성일 확인 필요"))
        if k in ("supply","tax","total") and amount(f.raw) is None:review.append((k,"금액 형식 확인 필요; 원문 문자 수정하지 않음"))
    vals={k:amount(fields[k].raw) if k in fields else None for k in ("supply","tax","total")}
    if all(v is not None for v in vals.values()) and vals["supply"]+vals["tax"]!=vals["total"]:
        review.append(("total","공급가액 + 세액 ≠ 합계"))
    if items:
        for k,i in (("supply",3),("tax",4)):
            line_total=sum((amount(t["values"][i]) for t in items),Decimal(0))
            if vals[k] is not None and line_total!=vals[k]:review.append((k,"품목 합계와 문서 금액 불일치"))
        for item in items:
            if amount(item["values"][1])*amount(item["values"][2])!=amount(item["values"][3]):review.append(("item",f"P{item['page']}: 수량 × 단가 ≠ 품목 공급가액 (할인/단위 검토)"))
            if item["confidence"] is not None and item["confidence"]<.85:review.append(("item","품목 OCR 신뢰도 낮음"))
    else:review.append(("item","품목 표 미검출/표 형식 확인 필요"))
    return {"fields":fields,"candidates":candidates,"items":items,"review":review,"pages":sorted(bypage),"document_id":group_id,
        "type":"tax_invoice_candidate" if len(fields)>=3 else "unclassified","validation":"REVIEW_REQUIRED" if review else "CHECKED_NOT_APPROVED"}

def recognize(spans):
    if not spans:raise ToolError("No extracted text.")
    bypage={}
    for s in spans:bypage.setdefault(s.page,[]).append(s)
    approvals={}
    for page,ss in bypage.items():
        approvals[page]=set()
        for row in rows(ss):
            for j in range(len(row)):
                f=_label_value(row,j,LABELS['approval_no'])
                if f:approvals[page].add(f[1].strip())
    distinct=set().union(*approvals.values())
    if len(distinct)<=1:
        result=_single(spans,next(iter(distinct),""));result['documents']=[dict(result)];return result
    # More than one invoice: only group pages carrying the same unambiguous approval
    # number. Unlabelled or mixed pages stay independent, never silently cross-joined.
    groups={}
    for page in sorted(bypage):
        keys=approvals[page]
        key=next(iter(keys)) if len(keys)==1 else f"P{page:03}-UNASSIGNED"
        groups.setdefault(key,[]).extend(bypage[page])
    docs=[]
    for key,ss in groups.items():
        result=_single(ss,key)
        if key.endswith('-UNASSIGNED'):
            result['review'].append(('approval_no','페이지 승인번호 누락/중복; 다른 문서와 병합 금지'))
            result['validation']='REVIEW_REQUIRED'
            if len(set().union(*(approvals[p] for p in result['pages'])))>1:
                # A page with multiple distinct approval IDs cannot be separated safely
                # using this heuristic. Preserve candidates/raw cells but no master values.
                result['fields']={};result['items']=[]
                result['type']='ambiguous_page_review'
        docs.append(result)
    return {'fields':{},'candidates':{},'items':[],'documents':docs,'pages':sorted(bypage),'document_id':'',
        'review':[('approval_no',f'복수 승인번호 후보 {len(distinct)}개: 개별 문서는 Excel에서 검토')],
        'type':'multiple_invoice_candidates','validation':'REVIEW_REQUIRED'}
