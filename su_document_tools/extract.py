"""Extract explicitly selected ordinary files. OCR requires explicit local model config."""
from dataclasses import dataclass, asdict
from pathlib import Path
import json, re, statistics
from .safety import ToolError, input_file, ordinary_pdf, atomic_output, IMAGE_EXTS, enable_offline_guard
from .convert import open_image, rgb, selected_pages
from PIL import Image, ImageOps
from functools import lru_cache
from math import ceil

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
    first_text:str|None = None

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

def pdf_spans(path, pages=None):
    import pypdfium2 as pdfium
    ordinary_pdf(path)
    doc=pdfium.PdfDocument(path); out=[]
    try:
        for n in selected_pages(len(doc), pages):
            i = n-1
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
    # Reuse one session on the serial worker. Reload when any asset changes.
    assets = [config, *(Path(v) for v in params.values())]
    signature = tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in assets)
    return _load_engine(signature, tuple(params.items()), json.dumps(data))

@lru_cache(maxsize=1)
def _load_engine(signature, paths, profile):
    data = json.loads(profile)
    params = dict(paths)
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
    # Give the detector context on wide single-line captures without scaling text.
    height = im.height
    top = 0
    if im.width >= 600 and im.width >= 4 * height and height < 300:
        top = (300 - height) // 2
        im = ImageOps.expand(im.convert("RGB"), (0, top, 0, 300 - height - top), fill="white")
    raw=engine(np.asarray(im.convert("RGB"))[:,:,::-1].copy())
    out=[]
    if raw.boxes is None: return out
    for box,txt,score in zip(raw.boxes,raw.txts,raw.scores):
        xs=[float(x)/scale for x,y in box]
        ys=[min(height, max(0, float(y) - top))/scale for x,y in box]
        if max(ys) <= min(ys):
            continue
        out.append(Span(page,str(txt),min(xs),min(ys),max(xs),max(ys),float(score),"ocr"))
    return out

def read_scan(image, engine, page=1, scale=1.0):
    """Keep whole-pass results together so retry boxes never duplicate amounts."""
    image = rgb(image)
    spans = ocr_image(image, engine, page, scale)

    def uncertain(items):
        return not items or statistics.median(s.confidence for s in items) < .85

    def quality(items):
        return sum(len(s.text.strip()) * s.confidence ** 2 for s in items)

    # Enlarging already legible numbers can split a line into overlapping boxes.
    if max(image.size) <= 900 and uncertain(spans):
        larger = image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS)
        retry = ocr_image(larger, engine, page, scale * 2)
        if quality(retry) > quality(spans):
            image, spans, scale = larger, retry, scale * 2
    if uncertain(spans):
        contrast = ImageOps.autocontrast(ImageOps.grayscale(image))
        retry = ocr_image(contrast, engine, page, scale)
        if quality(retry) > quality(spans):
            spans = retry
    # Recheck uncertain horizontal lines without the orientation classifier.
    # Two margins must agree. Keep the lower confidence for manual review.
    for s in sorted(spans, key=lambda v: v.confidence)[:16]:
        if s.confidence >= .85 or s.x1-s.x0 < s.y1-s.y0:
            continue
        x,y,r,b = (round(v*scale) for v in (s.x0,s.y0,s.x1,s.y1))
        if b <= y or r <= x or (r-x)*(b-y) > 1_000_000:
            continue
        import numpy as np
        crops = []
        for margin in (1, 4):
            crop = image.crop((max(0,x-margin), max(0,y-margin),
                               min(image.width,r+margin), min(image.height,b+margin)))
            crops.append(np.asarray(crop)[:,:,::-1].copy())
        try:
            check = engine.recognize_txt(crops)
        except Exception:
            # Optional refinement must never discard a successful first pass.
            continue
        if (check.txts and len(check.txts)==2 and check.txts[0].strip()
                and check.txts[0]==check.txts[1] and min(check.scores) >= .90):
            if s.text != check.txts[0]:
                s.first_text = s.text
                s.text = check.txts[0]
    return spans

def _screen_path(image, span, engine):
    """Read drive paths in pieces only where separate diagonal strokes are visible."""
    import cv2
    import numpy as np
    from difflib import SequenceMatcher
    x, y, r, b = map(round, (span.x0, span.y0, span.x1, span.y1))
    line = image.crop((max(0,x-2),max(0,y-2),min(image.width,r+2),min(image.height,b+2)))
    gray = np.asarray(line.convert("L"))
    if np.median(gray) < 128:
        line = ImageOps.invert(line)
        gray = 255-gray
    best = []
    for threshold in (150,180,205):
        _, labels, stats, _ = cv2.connectedComponentsWithStats((gray<threshold).astype('uint8'))
        cuts = []
        for i,(left,top,w,h,area) in enumerate(stats[1:],1):
            if h < max(7,line.height*.34) or not .23*h < w < .72*h:
                continue
            ys,xs = np.where(labels[top:top+h,left:left+w]==i)
            slope = np.polyfit(ys,xs,1)[0]
            if .24 < abs(slope) < .66 and np.std(xs-ys*slope) < max(.85,h*.06):
                cuts.append((int(left),int(left+w),"\\" if slope>0 else "/",int(top),int(top+h)))
        if len(cuts)>len(best):
            best = sorted(cuts)
    if not 2 <= len(best) <= 20 or best[0][0]>line.height*1.8:
        return
    mid = round(statistics.median((a+b)/2 for _,_,_,a,b in best))
    height = statistics.median(b-a for _,_,_,a,b in best)
    if any(abs((a+b)/2-mid)>height*.2 for _,_,_,a,b in best):
        return
    crops=[]
    for left,right in zip([0]+[k[1] for k in best],[k[0] for k in best]+[line.width]):
        if right-left < 2:
            return
        for margin in (2,4):
            half=round(height/2)+margin
            segment=line.crop((left+int(left>0),max(0,mid-half),right-int(right<line.width),min(line.height,mid+half)))
            if segment.width<2:
                return
            crops.append(np.asarray(ImageOps.expand(segment,(2,0),fill="white"))[:,:,::-1].copy())
    result=engine.recognize_txt(crops)
    if not result.txts or len(result.txts)!=len(crops):
        return
    parts=[span.text[:2]]
    for i in range(2,len(crops),2):
        j=max((i,i+1),key=lambda k:result.scores[k])
        word=result.txts[j].strip()
        if not word or result.scores[j]<.76 or re.search(r'[\\/|<>?*"]',word):
            return
        parts.append(word)
    text=parts[0]+''.join(cut[2]+word for cut,word in zip(best,parts[1:]))
    if text!=span.text and SequenceMatcher(None,text.lower(),span.text.lower()).ratio()>=.8:
        span.first_text=span.text
        span.text=text


def read_screen(image, engine):
    image=rgb(image)
    spans=read_scan(image,engine)
    # A small, solid-colour UI icon beside a label can be mistaken for one letter.
    def is_icon(span):
        if len(span.text.strip())!=1 or not (.65 <= (span.x1-span.x0)/max(1,span.y1-span.y0) <= 1.55):
            return False
        if not (8 <= span.y1-span.y0 <= 48 and span.text in ("J","√","0","✓","✔")):
            return False
        import numpy as np
        a=np.asarray(image.crop(tuple(map(round,(span.x0,span.y0,span.x1,span.y1)))))
        return bool((np.ptp(a,axis=2)>110).mean()>.46)
    spans=[s for s in spans if not is_icon(s)]
    remaining=6
    for span in spans:
        if remaining and re.match(r'^[A-Za-z]:.{5,}',span.text) and 8<=span.y1-span.y0<=96 and span.x1-span.x0<=2400:
            remaining-=1
            try:
                _screen_path(image,span,engine)
            except Exception:
                # Keep the original when optional line recognition isn't available.
                continue
    return spans


def scan_region(image, engine, region, page=1, scale=1.0):
    if region is None:
        return read_scan(image, engine, page, scale)
    x, y, right, bottom = region
    left, top = int(x*image.width), int(y*image.height)
    crop = image.crop((left, top, ceil(right*image.width), ceil(bottom*image.height)))
    spans = read_scan(crop, engine, page, scale)
    for span in spans:
        span.x0 += left/scale
        span.x1 += left/scale
        span.y0 += top/scale
        span.y1 += top/scale
    return spans


def extract(path, config=None, *, force_pdf=False, pages=None, region=None):
    src=input_file(path,IMAGE_EXTS|{".pdf",".txt",".docx"})
    if pages is not None and src.suffix.lower() != ".pdf":
        raise ToolError("페이지 선택은 PDF에서만 지원합니다.")
    if region is not None:
        left, top, right, bottom = region
        if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
            raise ToolError("영역을 다시 선택하세요.")
        force_pdf = True
        if src.suffix.lower() not in IMAGE_EXTS | {".pdf"}:
            raise ToolError("영역 OCR은 PDF 또는 이미지에서만 지원합니다.")
    if src.suffix.lower()==".docx":
        from .docx import docx_spans
        return docx_spans(src)
    if src.suffix.lower()==".txt":
        t=src.read_text(encoding="utf-8-sig")
        return [Span(1,s,0,i*15,max(1,len(s))*8,i*15+12,None,"plain_text") for i,s in enumerate(t.splitlines()) if s.strip()]
    if src.suffix.lower() in IMAGE_EXTS:
        result = scan_region(open_image(src), ocr_engine(config), region)
        if not result:
            raise ToolError("인식된 글자가 없습니다. 이미지와 모델 언어를 확인하세요.")
        return result
    ids = selected_pages(len(ordinary_pdf(src).pages), pages)
    spans=[] if force_pdf else pdf_spans(src, ids)
    existing={s.page for s in spans}
    missing=set(ids)-existing
    if missing:
        if not config: raise ToolError("Some PDF pages have no text layer. Approved local OCR models required.")
        import pypdfium2 as pdfium
        engine=ocr_engine(config);doc=pdfium.PdfDocument(src)
        try:
            for n in sorted(missing):
                page=doc[n-1]
                try:
                    w,h=page.get_size()
                    scale = next((dpi/72 for dpi in (300, 250, 200)
                                  if ceil(w*dpi/72)*ceil(h*dpi/72) <= 60_000_000), None)
                    if scale is None:raise ToolError("OCR render exceeds pixel limit.")
                    bitmap=page.render(scale=scale)
                    try:
                        found = scan_region(bitmap.to_pil().copy(),engine,region,n,scale)
                        for span in found:
                            span.x1 = min(w, span.x1)
                            span.y1 = min(h, span.y1)
                        spans.extend(found)
                    finally:bitmap.close()
                finally:page.close()
        finally:doc.close()
        if not spans:
            raise ToolError("PDF에서 인식된 글자가 없습니다.")
    return sorted(spans, key=lambda span: span.page)

def save_text(spans,dst,*,page_ids=None):
    with atomic_output(dst) as tmp:
        pages=[]
        for p in page_ids or sorted({s.page for s in spans}):
            pages.append(f"=== LOGICAL DOCX SECTION {p} (not visual page) ===" if any(s.source=="docx_logical" for s in spans) else f"=== PAGE {p} ===")
            pages.extend(" | ".join(s.text for s in row) for row in rows([s for s in spans if s.page==p]))
        tmp.write_text("\n".join(pages),encoding="utf-8-sig")

def save_spans(spans,dst):
    with atomic_output(dst) as tmp:
        tmp.write_text(json.dumps([asdict(s) for s in spans],ensure_ascii=False,indent=2),encoding="utf-8")
