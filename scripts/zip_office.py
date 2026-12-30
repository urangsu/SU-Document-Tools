"""Archive a freshly staged test build without run history or machine state."""
from pathlib import Path
import hashlib, zipfile
root=Path(__file__).resolve().parents[1]
base=root/"build/SU-Docs-1.0-RC"
archive=base.parent/(base.name+".zip")
items=[]
for path in base.rglob("*"):
    if not path.is_file():continue
    rel=path.relative_to(base)
    if "__pycache__" in rel.parts or path.suffix.lower() in {".pyc",".log",".pdb"}:continue
    if rel.parts[0]=="data" and rel.parts[1:4]!=("engines","upscale-models","RealESRGAN_General_x4_v3"):continue
    if rel.name in {"settings.json","profiles.json","history.json","presets.json","direct_url.json"}:continue
    items.append((path,rel))
required={"SU-Docs.exe","su.office","filee.portable","runtime/pythonw.exe","Start-SU-Docs.cmd","native/ocr/rec.onnx","su_document_tools/instant.py","engines/pandoc/pandoc.exe","engines/upscayl-bin/upscayl-bin.exe","engines/rhwp/rhwp.exe","engines/7zip/7z.exe","dotnet/dotnet.exe"}
missing=required-{rel.as_posix() for _,rel in items}
if missing:raise ValueError(missing)
with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    for file,rel in items:z.write(file,(Path(base.name)/rel).as_posix())
with zipfile.ZipFile(archive) as z:
    bad=z.testzip()
    if bad:raise ValueError(bad)
with archive.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
archive.with_suffix(".sha256").write_text(digest+"  "+archive.name+"\n",encoding="ascii")
print(len(items),archive.stat().st_size,digest)
