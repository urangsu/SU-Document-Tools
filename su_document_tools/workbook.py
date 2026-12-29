"""Excel text cells are untrusted data, never formulas or hyperlinks."""
import statistics
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from .invoice import recognize, LABELS, amount
from .extract import rows
from .safety import atomic_output, ToolError

def put(ws,r,c,v):
    cell=ws.cell(r,c)
    if isinstance(v,str):
        # Trim only the cell edges. Keep internal spacing and never evaluate OCR as a formula.
        text = v.strip()
        cell.value = text or None
        if text:
            cell.data_type = "s"
    else:cell.value=v
    return cell

def append(ws,values):
    r=ws.max_row+1 if ws["A1"].value is not None else 1
    for i,v in enumerate(values,1):put(ws,r,i,v)

def styling(ws):
    ws.freeze_panes="A2"
    if ws.max_row>1:ws.auto_filter.ref=ws.dimensions
    for cell in ws[1]:
        cell.fill=PatternFill("solid",fgColor="1F4E78");cell.font=Font(color="FFFFFF",bold=True)
    for col in ws.columns:
        width=max((len(str(c.value or "")) for c in col),default=0)
        ws.column_dimensions[get_column_letter(col[0].column)].width=min(60,max(10,width+3))
    for row in ws.iter_rows(min_row=2):
        for c in row:c.alignment=Alignment(vertical="top",wrap_text=True)

def build_grid(spans):
    groups=rows(spans)
    starts=[]
    for group in groups:
        for s in group:
            if not starts or min(abs(x-s.x0) for x in starts)>15:starts.append(s.x0)
    starts=sorted(starts)
    if len(starts)>100:raise ToolError("Page has more than 100 distinct column anchors; review source manually.")
    matrix=[]
    for group in groups:
        line=[""]*len(starts)
        for s in group:
            idx=min(range(len(starts)),key=lambda i:abs(starts[i]-s.x0))
            line[idx] = " | ".join(filter(None, (line[idx], s.text.strip())))
        matrix.append(line)
    return starts,matrix

def export_workbook(spans,dst,filename,*,page_ids=None):
    if Path(dst).suffix.lower()!=".xlsx":raise ToolError("XLSX output required.")
    result=recognize(spans)
    docs=result.get("documents",[result])
    wb=Workbook();summary=wb.active;summary.title="요약"
    append(summary,["원본 파일명","문서 유형(후보)","검토상태","페이지","확인필요","문서ID","페이지 목록"])
    master=wb.create_sheet("세금계산서");append(master,[*LABELS,"검토상태","문서ID","페이지 목록"])
    items=wb.create_sheet("품목");append(items,["승인번호 후보","페이지","품목","수량","단가","공급가액","세액","신뢰도","좌표","문서ID"])
    review=wb.create_sheet("확인필요");append(review,["필드","사유","후보값","페이지","좌표","신뢰도","수정값","문서ID"])
    candidates=wb.create_sheet("후보비교");append(candidates,["문서ID","필드","원본 후보","페이지","좌표","OCR 신뢰도","선택 후보 여부"])
    for doc in docs:
        fields=doc["fields"];doc_id=doc.get("document_id","");pages=doc.get("pages",sorted({s.page for s in spans}))
        page_list=",".join(str(p) for p in pages)
        append(summary,[Path(filename).name,doc["type"],doc["validation"],len(pages),len(doc["review"]),doc_id,page_list])
        append(master,[*[fields[k].raw if k in fields else "" for k in LABELS],doc["validation"],doc_id,page_list])
        for t in doc["items"]:append(items,[fields["approval_no"].raw if "approval_no" in fields else "",t["page"],*t["values"],t["confidence"],str(t["boxes"]),doc_id])
        for k,reason in doc["review"]:
            f=fields.get(k)
            append(review,[k,reason,f.raw if f else "",f.page if f else None,str(f.box) if f else "",f.confidence if f else None,"",doc_id])
        for k,options in doc.get("candidates",{}).items():
            for f in options:append(candidates,[doc_id,k,f.raw,f.page,str(f.box),f.confidence,"후보 선택" if f==fields.get(k) else "대안 후보"])
    if len(docs)>1:
        for k,reason in result["review"]:append(review,[k,reason,"",None,"",None,"",""])
    raw=wb.create_sheet("원본좌표");append(raw,["페이지","인식값","x0","y0","x1","y1","신뢰도","추출방식","재인식 전 값"])
    for s in spans:append(raw,[s.page,s.text,s.x0,s.y0,s.x1,s.y1,s.confidence,s.source,s.first_text])
    for p in page_ids or sorted({s.page for s in spans}):
        ws=wb.create_sheet(f"논리구역{p:03}" if any(s.source=="docx_logical" for s in spans) else f"P{p:03}")
        starts,matrix=build_grid([s for s in spans if s.page==p])
        append(ws,[f"X≈{x:.1f}" for x in starts] or ["인식된 글자 없음"])
        for line in matrix:append(ws,line)
    for ws in wb:styling(ws)
    with atomic_output(dst) as tmp:wb.save(tmp)
