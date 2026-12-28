"""Fail closed for unsupported, encrypted or ambiguous inputs; no DRM bypass."""
from __future__ import annotations
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

class ToolError(Exception):
    pass

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}
MAX_INPUT_BYTES = 500 * 1024 * 1024

def input_file(path, allowed=None):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ToolError("Regular explicitly selected file required; links are not accepted.")
    if allowed and p.suffix.lower() not in allowed:
        raise ToolError("Unsupported input extension.")
    if p.stat().st_size > MAX_INPUT_BYTES:
        raise ToolError("File exceeds prototype 500 MiB limit.")
    return p

def ordinary_pdf(path):
    from pypdf import PdfReader
    p = input_file(path, {".pdf"})
    try:
        r = PdfReader(p)
    except Exception as e:
        raise ToolError("Cannot read ordinary PDF; unsupported or protected file.") from e
    if r.is_encrypted:
        raise ToolError("Protected/encrypted PDF not processed; request an approved export.")
    if len(r.pages) > 1000:
        raise ToolError("Prototype page limit is 1,000.")
    return r

@contextmanager
def atomic_output(path, suffix=None):
    """Same-directory staging + exclusive hard link, no replacement."""
    p = Path(path)
    if p.exists() or p.is_symlink():
        raise ToolError(f"Output already exists: {p.name}. Choose a new filename.")
    if not p.parent.is_dir():
        raise ToolError("Choose an existing output folder.")
    fd, tmp = tempfile.mkstemp(prefix=".su_", suffix=suffix or p.suffix, dir=p.parent)
    os.close(fd)
    t = Path(tmp)
    try:
        yield t
        try:
            os.link(t, p)
        except FileExistsError as e:
            raise ToolError("Output conflict; source and existing result preserved.") from e
        except OSError as e:
            raise ToolError("Output location does not support exclusive publication; choose a local folder.") from e
    finally:
        t.unlink(missing_ok=True)


_OFFLINE_GUARD=False
def enable_offline_guard():
    """Defense in depth: block Python-level networking. Not an OS firewall."""
    global _OFFLINE_GUARD
    if _OFFLINE_GUARD:return
    import sys
    def reject(event,args):
        if event in {"socket.connect","socket.getaddrinfo","socket.gethostbyname","socket.gethostbyaddr","socket.getnameinfo","socket.sendto"}:
            raise ToolError("Network access is disabled in the local document tool.")
    sys.addaudithook(reject)
    _OFFLINE_GUARD=True
