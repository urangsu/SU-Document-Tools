"""Offline CLI; run with python -m su_document_tools.cli."""
import argparse,sys
from .safety import ToolError, enable_offline_guard
from .convert import image_convert,images_to_pdf,pdf_export,pdf_to_images,parse_pages
from .archives import create_zip,extract_zip
from .extract import extract,save_text,save_spans
from .workbook import export_workbook

def main(argv=None):
    enable_offline_guard()
    p=argparse.ArgumentParser(prog="su-doc",description="Local document conversion. Only authorized, ordinary files.")
    sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("image");s.add_argument("source");s.add_argument("output");s.add_argument("--quality",type=int,default=90);s.add_argument("--max-width",type=int);s.add_argument("--max-height",type=int)
    s=sub.add_parser("image-pdf");s.add_argument("output");s.add_argument("sources",nargs="+");s.add_argument("--dpi",type=int,default=150)
    s=sub.add_parser("pdf");s.add_argument("output");s.add_argument("sources",nargs="+");s.add_argument("--pages");s.add_argument("--rotate",type=int,default=0);s.add_argument("--compress",action="store_true")
    s=sub.add_parser("pdf-images");s.add_argument("source");s.add_argument("outdir");s.add_argument("--format",choices=("png","jpg","webp"),default="png");s.add_argument("--pages");s.add_argument("--dpi",type=int,default=150)
    s=sub.add_parser("zip");s.add_argument("output");s.add_argument("sources",nargs="+")
    s=sub.add_parser("unzip");s.add_argument("source");s.add_argument("outdir")
    s=sub.add_parser("searchable-pdf");s.add_argument("source");s.add_argument("output");s.add_argument("--model-config",required=True);s.add_argument("--font");s.add_argument("--dpi",type=int,default=150)
    s=sub.add_parser("extract",help="Native PDF/DOCX/TXT or local OCR, export text/JSON/Excel");s.add_argument("source");s.add_argument("output");s.add_argument("--model-config");s.add_argument("--format",choices=("txt","json","xlsx"),default="txt")
    a=p.parse_args(argv)
    try:
        if a.cmd=="image":image_convert(a.source,a.output,a.quality,a.max_width,a.max_height)
        elif a.cmd=="image-pdf":images_to_pdf(a.sources,a.output,a.dpi)
        elif a.cmd=="pdf":pdf_export(a.sources,a.output,parse_pages(a.pages),a.rotate,a.compress)
        elif a.cmd=="pdf-images":pdf_to_images(a.source,a.outdir,a.format,parse_pages(a.pages),a.dpi)
        elif a.cmd=="zip":create_zip(a.sources,a.output)
        elif a.cmd=="unzip":extract_zip(a.source,a.outdir)
        elif a.cmd=="searchable-pdf":
            from .searchable import export_searchable_pdf
            export_searchable_pdf(a.source,a.output,extract(a.source,a.model_config),a.font,a.dpi)
        elif a.cmd=="extract":
            data=extract(a.source,a.model_config)
            if a.format=="txt":save_text(data,a.output)
            elif a.format=="json":save_spans(data,a.output)
            else:export_workbook(data,a.output,a.source)
        return 0
    except (ToolError,OSError,ValueError) as exc:
        print("ERROR:",exc,file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
