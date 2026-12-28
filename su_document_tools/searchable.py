"""Build an invisible OCR text layer on ordinary images/PDFs; never strips protection."""
import io
from pathlib import Path
from pypdf import PdfWriter, PdfReader
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from .safety import IMAGE_EXTS, ToolError, input_file, ordinary_pdf, atomic_output
from .convert import open_image, rgb

def font_for(spans,path):
    chars=set("".join(s.text for s in spans))
    if not path:
        if any(ord(c)>127 for c in chars):
            raise ToolError("Non-ASCII text requires approved local Unicode TrueType font.")
        return "Helvetica"
    font=input_file(path,{".ttf"})
    name="SU_LocalFont"
    try:obj=TTFont(name,str(font))
    except Exception as exc:raise ToolError("Cannot load approved TrueType font.") from exc
    unsupported=[c for c in chars if not c.isspace() and ord(c) not in obj.face.charWidths]
    if unsupported:raise ToolError("Selected font lacks some OCR characters; choose a compatible font.")
    pdfmetrics.registerFont(obj)
    return name

def layer(c,spans,height,font,scale=1.0):
    for s in spans:
        if not s.text.strip():continue
        x,y=s.x0*scale,height-s.y1*scale
        size=max(1,(s.y1-s.y0)*scale*.85)
        target=max(1,(s.x1-s.x0)*scale)
        width=pdfmetrics.stringWidth(s.text,font,size)
        t=c.beginText(x,y)
        t.setFont(font,size);t.setTextRenderMode(3)
        if width>0:t.setHorizScale(100*target/width)
        t.textOut(s.text);c.drawText(t)

def export_searchable_pdf(src,dst,spans,font=None,dpi=150):
    p=input_file(src, IMAGE_EXTS|{".pdf"})
    if Path(dst).suffix.lower()!=".pdf":raise ToolError("PDF output required.")
    if not spans:raise ToolError("No recognized text to add.")
    ocr_spans=[s for s in spans if s.source=="ocr"]
    if p.suffix.lower() in IMAGE_EXTS:
        if not ocr_spans or any(s.page!=1 for s in ocr_spans):raise ToolError("Image searchable PDF requires page-1 OCR spans.")
        if not 72<=dpi<=600:raise ToolError("DPI range 72–600.")
        fn=font_for(ocr_spans,font);im=rgb(open_image(p));scale=72/dpi
        width,height=im.width*scale,im.height*scale
        if any(s.x0<0 or s.y0<0 or s.x1>im.width or s.y1>im.height for s in ocr_spans):raise ToolError("OCR boxes outside image.")
        with atomic_output(dst) as tmp:
            c=canvas.Canvas(str(tmp),pagesize=(width,height))
            c.drawImage(ImageReader(im),0,0,width=width,height=height)
            layer(c,ocr_spans,height,fn,scale);c.showPage();c.save()
        return
    reader=ordinary_pdf(p)
    if not ocr_spans:
        raise ToolError("No OCR pages to supplement; PDF already has native text.")
    fn=font_for(ocr_spans,font)
    writer=PdfWriter()
    for i,pdf_page in enumerate(reader.pages,1):
        page=writer.add_page(pdf_page)
        current=[s for s in ocr_spans if s.page==i]
        if not current:continue
        if page.rotation or float(page.cropbox.left)!=0 or float(page.cropbox.bottom)!=0 or page.cropbox!=page.mediabox:
            raise ToolError("Rotated/cropped/non-zero-origin OCR PDF needs geometry validation before overlay.")
        width,height=float(page.mediabox.width),float(page.mediabox.height)
        if any(s.x0<0 or s.y0<0 or s.x1>width or s.y1>height for s in current):raise ToolError("OCR boxes outside PDF page.")
        buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=(width,height));layer(c,current,height,fn);c.showPage();c.save();buf.seek(0)
        page.merge_page(PdfReader(buf).pages[0])
    with atomic_output(dst) as tmp:
        with tmp.open("wb") as f:writer.write(f)
