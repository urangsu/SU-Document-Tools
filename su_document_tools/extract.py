"""Extract explicitly selected ordinary files. OCR requires explicit local model config."""
from dataclasses import dataclass, asdict
from pathlib import Path
import json, re, statistics
from .safety import ToolError, input_file, ordinary_pdf, atomic_output, IMAGE_EXTS, enable_offline_guard
from .convert import open_image

@dataclass
class Span:
    page:int
    text:str
    x0:float
    y0:float
    x1:float
    y1:float
    confidence:float|None
    source:str

    @property
    def center(self): return (self.y0+self.y1)/2

def rows(spans):
    """Cluster visually aligned segments by baseline/height. No invented cells."""
    groups=[]
    for s in sorted(spans,key=lambda z:(z.center,z.x0)):
        if groups:
            prev=groups[-1]
            mid=statistics.median(x.center for x in prev)
            size=statistics.median(max(1,x.y1-x.y0) for x in prev)
            if abs(s.center-mid)<=max(2,min(size,s.y1-s.y0)*.48):
                prev.append(s); continue
        groups.append([s])
    return [sorted(g,key=lambda z:z.x0) for g in groups]

def pdf_spans(path):
    import pypdfium2 as pdfium
    ordinary_pdf(path)
    doc=pdfium.PdfDocument(path); out=[]
    try:
        for i in range(len(doc)):
            page=doc[i]; height=page.get_height(); tp=page.get_textpage()
            chars=[]
            try:
                pending_space=False
                for j in range(tp.count_chars()):
                    c=tp.get_text_range(j,1)
                    if "\n" in c or "\r" in c:
                        pending_space=False
                        continue
                    if not c.strip():
                        if c:pending_space=True
                        continue
                    if pending_space:
                        c=" "+c
                        pending_space=False
                    try:a,b,d,e=tp.get_charbox(j)
                    except Exception:continue
                    if d>a and e>b:chars.append(Span(i+1,c,a,height-e,d,height-b,None,"pdf_text"))
                for row in rows(chars):
                    # Group nearby glyphs, preserve column gaps.
                    current=[]
                    for s in row:
                        if current:
                            h=statistics.median(t.y1-t.y0 for t in current)
                            gap=s.x0-current[-1].x1
                            if gap>max(8,h*1.15):
                                out.append(join_spans(current)); current=[]
                        # Native text extraction provides actual spaces. Guessing them
                        # from glyph side bearings corrupts invoice IDs and numeric values.
                        if not current:
                            s=Span(s.page,s.text.lstrip(),s.x0,s.y0,s.x1,s.y1,s.confidence,s.source)
                        current.append(s)
                    if current:out.append(join_spans(current))
            finally:tp.close();page.close()
    finally:doc.close()
    return out

def join_spans(seq):
    conf=[s.confidence for s in seq if s.confidence is not None]
    return Span(seq[0].page,"".join(x.text for x in seq),min(x.x0 for x in seq),min(x.y0 for x in seq),max(x.x1 for x in seq),max(x.y1 for x in seq),min(conf) if conf else None,seq[0].source)

def ocr_engine(config):
    if not config:raise ToolError("OCR unavailable: provide an approved local model configuration.")
    config=input_file(config,{".json"})
    try:data=json.loads(config.read_text(encoding="utf-8"))
    except Exception as e:raise ToolError("Invalid OCR config.") from e
    # Fail before import when any dependency assets would be missing. All four explicit.
    keys={"det":"Det.model_path","cls":"Cls.model_path","rec":"Rec.model_path","dict":"Rec.rec_keys_path"}
    params={}
    for k,v in keys.items():
        try:
            path=Path(data[k])
            if not path.is_absolute(): path=config.parent/path
            params[v]=str(input_file(path,{".onnx"} if k!="dict" else {".txt"}).resolve())
        except (KeyError,TypeError) as e:raise ToolError("OCR requires det, cls, rec, dict local files.") from e
    enable_offline_guard()
    try:
        from rapidocr import RapidOCR
        from rapidocr.utils.typings import EngineType, OCRVersion, ModelType, LangRec
    except ImportError as e:raise ToolError("OCR runtime not installed; use approved offline wheel package.") from e
    # RapidOCR 3.10 requires enum values, not strings, for these parameters.
    # Retain low-confidence candidates for human review rather than dropping them silently.
    try:
        for section in ("Det","Cls","Rec"):
            key=section.lower()
            version=OCRVersion(data.get(key+"_version","PP-OCRv4" if section=="Cls" else "PP-OCRv5"))
            params[section+".engine_type"]=EngineType.ONNXRUNTIME
            params[section+".ocr_version"]=version
            params[section+".model_type"]=ModelType(data.get(key+"_type","small" if version.value=="PP-OCRv6" else "mobile"))
        language=data.get("language","korean")
        params["Rec.lang_type"]=LangRec({"ko":"korean","zh":"ch"}.get(language,language))
        params["Global.text_score"]=.2
        params["EngineConfig.onnxruntime.intra_op_num_threads"]=2
        params["EngineConfig.onnxruntime.inter_op_num_threads"]=1
        return RapidOCR(params=params)
    except (ValueError,TypeError) as e:raise ToolError("Invalid local OCR model profile.") from e

def ocr_image(im, engine, page=1, scale=1.0):
    import numpy as np
    raw=engine(np.asarray(im.convert("RGB"))[:,:,::-1].copy())
    out=[]
    if raw.boxes is None: return out
    for box,txt,score in zip(raw.boxes,raw.txts,raw.scores):
        xs=[float(x)/scale for x,y in box];ys=[float(y)/scale for x,y in box]
        out.append(Span(page,str(txt),min(xs),min(ys),max(xs),max(ys),float(score),"ocr"))
    return out

def extract(path, config=None):
    src=input_file(path,IMAGE_EXTS|{".pdf",".txt",".docx"})
    if src.suffix.lower()==".docx":
        from .docx import docx_spans
        return docx_spans(src)
    if src.suffix.lower()==".txt":
        t=src.read_text(encoding="utf-8-sig")
        return [Span(1,s,0,i*15,max(1,len(s))*8,i*15+12,None,"plain_text") for i,s in enumerate(t.splitlines()) if s.strip()]
    if src.suffix.lower() in IMAGE_EXTS: return ocr_image(open_image(src),ocr_engine(config))
    spans=pdf_spans(src)
    page_count=len(ordinary_pdf(src).pages)
    existing={s.page for s in spans}
    missing=set(range(1,page_count+1))-existing
    if missing:
        if not config: raise ToolError("Some PDF pages have no text layer. Approved local OCR models required.")
        import pypdfium2 as pdfium
        engine=ocr_engine(config);doc=pdfium.PdfDocument(src);scale=200/72
        try:
            for n in sorted(missing):
                page=doc[n-1]
                try:
                    w,h=page.get_size()
                    if w*h*scale*scale>60_000_000:raise ToolError("OCR render exceeds pixel limit.")
                    bitmap=page.render(scale=scale)
                    try: spans.extend(ocr_image(bitmap.to_pil().copy(),engine,n,scale))
                    finally:bitmap.close()
                finally:page.close()
        finally:doc.close()
    return spans

def save_text(spans,dst):
    with atomic_output(dst) as tmp:
        pages=[]
        for p in sorted({s.page for s in spans}):
            pages.append(f"=== LOGICAL DOCX SECTION {p} (not visual page) ===" if any(s.source=="docx_logical" for s in spans) else f"=== PAGE {p} ===")
            pages.extend(" | ".join(s.text for s in row) for row in rows([s for s in spans if s.page==p]))
        tmp.write_text("\n".join(pages),encoding="utf-8-sig")

def save_spans(spans,dst):
    with atomic_output(dst) as tmp:
        tmp.write_text(json.dumps([asdict(s) for s in spans],ensure_ascii=False,indent=2),encoding="utf-8")
