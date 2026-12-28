# Verified 0.1.0

Cloud Linux, Python 3.12.16, Pillow 13.0.0, pypdf 6.21.4, pypdfium2 5.13.0, openpyxl 3.1.5.

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v`: **16 tests passed** (synthetic fixtures generated at runtime).

- PNG → WEBP resize; JPG alpha flatten; no-overwrite; extension/signature mismatch refusal
- images → PDF, page selection+rotation, PNG render, PDF merge; encrypted PDF refused
- ZIP roundtrip; path traversal/backslash rejection
- native PDF text / geometry 2 pages
- DOCX logical table extraction (not visual page)
- synthetic invoice fields, item row, amount mismatch, low confidence and Excel page/coordinate sheets; formula text remains literal
- OCR missing local configuration/model refusal (live RapidOCR absent)
- Searchable PDF invisible text layer from synthetic OCR spans (image and blank ordinary PDF; verify extracted text) and non-ASCII missing font refusal
- Python-level network audit guard DNS call refusal
- single worker queued cancellation
- CLI success and conflict exit codes

Actual UI display unavailable (DISPLAY unset, Xvfb unavailable). Tk import confirmed; UI visual and Windows tests not run. RapidOCR/ONNX Runtime and company models not installed in this environment, so actual OCR output still needs verification. Existing V1 source was not changed. No real company documents processed.
