"""ZIP with bounded extraction, no links/absolute paths/traversal or scripts executed."""
from pathlib import Path, PurePosixPath
import re, stat, shutil, zipfile
from .safety import ToolError, input_file, atomic_output, MAX_INPUT_BYTES
MAX_ENTRIES=10000
MAX_EXPANDED=1024*1024*1024
RESERVED={"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]}

def safe_name(name):
    if not name or "\\" in name or ":" in name or name.startswith("/") or "\x00" in name:
        raise ToolError("Unsafe archive path.")
    p=PurePosixPath(name)
    if any(x in (".","..") or x.endswith((" ",".")) or x.split(".")[0].upper() in RESERVED or re.search(r'[<>:"|?*\x00-\x1f]', x) for x in p.parts):
        raise ToolError("Unsafe archive path.")
    return p

def create_zip(sources,dst):
    if not sources or Path(dst).suffix.lower() != ".zip": raise ToolError("Choose files and ZIP output.")
    files=[]; names=set(); total=0
    for src in sources:
        p=input_file(src); safe_name(p.name)
        if p.name.casefold() in names: raise ToolError("Duplicate case-insensitive filename in archive.")
        names.add(p.name.casefold()); total+=p.stat().st_size; files.append(p)
    if len(files)>MAX_ENTRIES or total>MAX_EXPANDED: raise ToolError("Archive input size/entry limit.")
    with atomic_output(dst) as tmp:
        with zipfile.ZipFile(tmp,"w",zipfile.ZIP_DEFLATED) as z:
            for p in files: z.write(p,p.name)

def extract_zip(src,dst):
    p=input_file(src,{".zip"}); dest=Path(dst)
    if dest.exists() or dest.is_symlink(): raise ToolError("Choose a new extraction folder.")
    try:
        z=zipfile.ZipFile(p)
    except Exception as e: raise ToolError("Invalid/unsupported ZIP.") from e
    with z:
        infos=z.infolist(); total=sum(i.file_size for i in infos)
        if len(infos)>MAX_ENTRIES or total>MAX_EXPANDED: raise ToolError("Archive exceeds safe extraction limits.")
        names=set(); validated=[]
        for i in infos:
            n=safe_name(i.filename)
            mode=(i.external_attr>>16)&0o170000
            if i.flag_bits&1 or mode not in (0,stat.S_IFREG,stat.S_IFDIR):
                raise ToolError("Encrypted archive, symlink or special member refused.")
            if i.file_size>MAX_INPUT_BYTES or (i.file_size>10*1024*1024 and i.compress_size < i.file_size/1000):
                raise ToolError("Potential archive bomb.")
            key=str(n).casefold()
            if key in names: raise ToolError("Duplicate archive path.")
            names.add(key); validated.append((i,n))
        dest.mkdir(exist_ok=False)
        try:
            written=0
            for i,n in validated:
                target=dest.joinpath(*n.parts)
                if i.is_dir(): target.mkdir(parents=True,exist_ok=True); continue
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as f,target.open("xb") as out:
                    while (chunk:=f.read(1024*1024)):
                        written+=len(chunk)
                        if written>MAX_EXPANDED: raise ToolError("Expanded data exceeds limit.")
                        out.write(chunk)
        except BaseException:
            shutil.rmtree(dest)
            raise
