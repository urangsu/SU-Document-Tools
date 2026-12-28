"""Text/table extraction from ordinary DOCX, never executing embedded content."""
import zipfile, xml.etree.ElementTree as ET
from .safety import ToolError, input_file
from .extract import Span

W="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
def text_of(el):
    return "".join(x.text or "" for x in el.iter(W+"t"))

def docx_spans(src):
    p=input_file(src,{".docx"})
    try:
        with zipfile.ZipFile(p) as z:
            infos=z.infolist()
            if len(infos)>10000 or sum(i.file_size for i in infos)>512*1024*1024 or any(i.flag_bits&1 for i in infos):
                raise ToolError("Protected or oversized DOCX not supported.")
            if "word/vbaProject.bin" in z.namelist():raise ToolError("Macro-enabled file not supported.")
            for name in ("word/document.xml","word/settings.xml"):
                if name not in z.namelist():continue
                if z.getinfo(name).file_size>20*1024*1024:raise ToolError("Oversized XML part.")
                if name=="word/settings.xml":
                    settings=ET.fromstring(z.read(name))
                    if settings.find(".//"+W+"documentProtection") is not None:
                        raise ToolError("Protected DOCX refused; obtain approved export.")
            root=ET.fromstring(z.read("word/document.xml"))
    except ToolError:raise
    except (zipfile.BadZipFile,KeyError,ET.ParseError) as e:raise ToolError("Invalid or protected DOCX.") from e
    body=root.find(W+"body");out=[];row=0
    if body is None:return out
    # DOCX pagination depends on installed renderer and fonts. Do NOT present these as actual pages.
    for el in body:
        if el.tag==W+"p":
            t=text_of(el)
            if t.strip():out.append(Span(1,t,0,row*20,max(1,len(t))*8,row*20+15,None,"docx_logical"));row+=1
        elif el.tag==W+"tbl":
            for tr in el.findall(W+"tr"):
                for i,tc in enumerate(tr.findall(W+"tc")):
                    t=text_of(tc)
                    if t.strip():out.append(Span(1,t,i*150,row*20,i*150+145,row*20+15,None,"docx_logical"))
                row+=1
    return out
