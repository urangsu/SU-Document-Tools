"""Page-aware export and preview. Both run on the serial PDF worker."""
from io import BytesIO
from pathlib import Path

from .convert import open_image, selected_pages, check_targets
from .extract import extract, save_text, save_spans
from .safety import ordinary_pdf, ToolError
from .workbook import export_workbook


def preview_bytes(src, number):
    if src.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium
        count = len(ordinary_pdf(src).pages)
        selected_pages(count, [number])
        doc = pdfium.PdfDocument(src)
        try:
            page = doc[number-1]
            try:
                width, height = page.get_size()
                bitmap = page.render(scale=min(1600/width, 1800/height))
                try:
                    image = bitmap.to_pil().copy()
                finally:
                    bitmap.close()
            finally:
                page.close()
        finally:
            doc.close()
    else:
        count = 1
        image = open_image(src)
        image.thumbnail((1600,1800))
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue(), count


def export_pages(src, destination, fmt, model, pages=None, force=False, region=None, separate=False):
    if fmt not in ("xlsx","txt","json"):
        raise ToolError("지원하지 않는 출력 형식입니다.")
    ids = selected_pages(len(ordinary_pdf(src).pages), pages) if src.suffix.lower()==".pdf" else [1]
    groups = [[n] for n in ids] if separate else [ids]
    targets = ([Path(destination)/f"{src.stem}_P{n:04}.{fmt}" for n in ids]
               if separate else [Path(destination)])
    check_targets(targets)
    spans = extract(src, model, force_pdf=force, pages=pages, region=region)
    for group, target in zip(groups, targets):
        current = [s for s in spans if s.page in group] if separate else spans
        if fmt == "xlsx":
            export_workbook(current, target, src, page_ids=group)
        elif fmt == "txt":
            save_text(current, target, page_ids=group)
        else:
            save_spans(current, target)
    return targets
