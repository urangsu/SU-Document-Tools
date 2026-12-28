from __future__ import annotations
import io
from pathlib import Path
from PIL import Image, ImageOps
from pypdf import PdfWriter
from .safety import ToolError, IMAGE_EXTS, ordinary_pdf, input_file, atomic_output
Image.MAX_IMAGE_PIXELS = 60_000_000

def open_image(path):
    p = input_file(path, IMAGE_EXTS)
    expected={".jpg":"JPEG",".jpeg":"JPEG",".png":"PNG",".webp":"WEBP",".tif":"TIFF",".tiff":"TIFF",".bmp":"BMP"}[p.suffix.lower()]
    try:
        with Image.open(p) as im:
            if im.format != expected:
                raise ToolError("Image signature and extension differ.")
            if im.width*im.height > Image.MAX_IMAGE_PIXELS or getattr(im,"n_frames",1) != 1:
                raise ToolError("Oversized or multi-frame image not supported by this input operation.")
            return ImageOps.exif_transpose(im).copy()
    except ToolError:
        raise
    except Exception as e:
        raise ToolError("Cannot read ordinary image; unsupported or corrupted input.") from e

def rgb(im):
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        out = Image.new("RGB", rgba.size, "white")
        out.paste(rgba, mask=rgba.getchannel("A"))
        return out
    return im.convert("RGB")

def image_convert(src, dst, quality=90, max_width=None, max_height=None):
    out = Path(dst); ext = out.suffix.lower()
    formats={".jpg":"JPEG",".jpeg":"JPEG",".png":"PNG",".webp":"WEBP"}
    if ext not in formats:
        raise ToolError("Choose JPG, PNG or WEBP.")
    if not 1 <= quality <= 100: raise ToolError("Quality must be 1–100.")
    im = open_image(src)
    if max_width or max_height:
        if any(v is not None and v < 1 for v in (max_width,max_height)): raise ToolError("Dimensions must be positive.")
        im.thumbnail((max_width or im.width, max_height or im.height), Image.Resampling.LANCZOS)
    if ext in {".jpg",".jpeg"}: im=rgb(im)
    elif im.mode not in ("RGB","RGBA","L","LA","P"): im=im.convert("RGBA")
    with atomic_output(out) as tmp:
        im.save(tmp, format=formats[ext], quality=quality, optimize=True)

def images_to_pdf(sources, dst, dpi=150):
    if not sources: raise ToolError("Select images.")
    if not 72 <= dpi <= 600: raise ToolError("DPI must be 72–600.")
    if Path(dst).suffix.lower() != ".pdf": raise ToolError("PDF output required.")
    writer=PdfWriter()
    from pypdf import PdfReader
    for p in sources:
        buf=io.BytesIO()
        rgb(open_image(p)).save(buf,format="PDF",resolution=dpi)
        buf.seek(0); writer.append(PdfReader(buf))
    with atomic_output(dst) as tmp:
        with tmp.open("wb") as f: writer.write(f)

def pdf_export(sources, dst, pages=None, rotation=0, compress=False):
    if not sources or Path(dst).suffix.lower() != ".pdf": raise ToolError("Select PDF input(s) and PDF output.")
    if rotation not in (0,90,180,270): raise ToolError("Rotation must be 0/90/180/270.")
    if pages is not None and len(sources)!=1: raise ToolError("Page selection supports one PDF.")
    w=PdfWriter()
    for src in sources:
        r=ordinary_pdf(src)
        ids=pages if pages is not None else list(range(1,len(r.pages)+1))
        if not ids or any(n<1 or n>len(r.pages) for n in ids): raise ToolError("Page number outside document.")
        if len(ids) != len(set(ids)): raise ToolError("Duplicate page numbers.")
        for n in ids:
            p=w.add_page(r.pages[n-1])
            if rotation: p.rotate(rotation)
            if compress: p.compress_content_streams()
    with atomic_output(dst) as tmp:
        with tmp.open("wb") as f: w.write(f)

def parse_pages(expr):
    if not expr: return None
    ids=[]
    for seg in expr.split(","):
        bits=seg.strip().split("-")
        try:
            if len(bits)==1: ids.append(int(bits[0]))
            elif len(bits)==2:
                a,b=map(int,bits)
                if a>b or b-a>1000: raise ValueError
                ids.extend(range(a,b+1))
            else: raise ValueError
        except ValueError as e: raise ToolError("Pages example: 1,3–5 (use ASCII hyphen).") from e
    if len(ids)>1000: raise ToolError("Page selection too large.")
    return ids

def pdf_to_images(src, outdir, fmt="png", pages=None, dpi=150):
    import pypdfium2 as pdfium
    r=ordinary_pdf(src); ids=pages if pages is not None else list(range(1,len(r.pages)+1))
    if not ids or any(n<1 or n>len(r.pages) for n in ids) or len(set(ids)) != len(ids): raise ToolError("Invalid page selection.")
    fmt=fmt.lower(); formats={"png":"PNG","jpg":"JPEG","webp":"WEBP"}
    if fmt not in formats or not 72<=dpi<=600: raise ToolError("Choose supported output format and DPI 72–600.")
    outdir=Path(outdir)
    if not outdir.is_dir(): raise ToolError("Choose existing output directory.")
    targets=[outdir/f"{Path(src).stem}_P{n:04}.{fmt}" for n in ids]
    if any(p.exists() or p.is_symlink() for p in targets): raise ToolError("At least one output exists; choose empty directory.")
    doc=pdfium.PdfDocument(src)
    results=[]
    try:
        for n,target in zip(ids,targets):
            page=doc[n-1]
            try:
                w,h=page.get_size()
                if (w*dpi/72)*(h*dpi/72)>60_000_000: raise ToolError("Rendered page exceeds pixel limit.")
                bitmap=page.render(scale=dpi/72)
                try: im=bitmap.to_pil().copy()
                finally: bitmap.close()
                if fmt=="jpg": im=rgb(im)
                with atomic_output(target) as tmp: im.save(tmp,format=formats[fmt],quality=90)
                results.append(target)
            finally: page.close()
    finally: doc.close()
    return results

def merge_zip(inputs,dst):
    from .archives import create_zip
    return create_zip(inputs,dst)


def selected_pages(count, pages=None):
    ids = list(range(1,count+1)) if pages is None else list(pages)
    if not ids or len(set(ids)) != len(ids) or any(n < 1 or n > count for n in ids):
        raise ToolError(f"1~{count} 사이의 페이지를 중복 없이 지정하세요.")
    return ids


def check_targets(paths):
    if any(path.exists() or path.is_symlink() for path in paths):
        raise ToolError("같은 이름의 파일이 있습니다. 다른 폴더를 선택하세요.")


def split_pdf(src, folder, expression="", by_range=False):
    reader = ordinary_pdf(src)
    ids = selected_pages(len(reader.pages), parse_pages(expression.strip()))
    if by_range:
        if not expression.strip():
            raise ToolError("분리할 범위를 입력하세요. 예: 1-3,4-7")
        groups = [parse_pages(part) for part in expression.split(",")]
    else:
        groups = [[n] for n in ids]
    paths = []
    for group in groups:
        tag = f"P{group[0]:04}" + (f"-P{group[-1]:04}" if len(group)>1 else "")
        paths.append(Path(folder) / f"{Path(src).stem}_{tag}.pdf")
    check_targets(paths)
    for group, path in zip(groups, paths):
        writer = PdfWriter()
        for n in group:
            writer.add_page(reader.pages[n-1])
        with atomic_output(path) as tmp:
            with tmp.open("wb") as stream:
                writer.write(stream)
    return paths
