# Verified 0.2.0

Cloud Linux, Python 3.12.16, Pillow 13.0.0, pypdf 6.21.4, pypdfium2 5.13.0, openpyxl 3.1.5.

`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v`: **22 tests passed** (16 core + 6 Qt GUI) (synthetic fixtures generated at runtime).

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

Qt GUI executed headlessly with PySide6-Essentials 6.10.2 / shiboken6 6.10.2, software offscreen; rendered 1240×820 screenshots visually inspected. Six GUI tests verify native navigation/theme, local-file dragging, actual PNG → WEBP clicked operation and queue, actual PDF-based invoice preview + field extraction + XLSX export, 180/210ms transitions, and keyboard quick palette conversion. Real PDF glyph-side-bearing spacing bug surfaced and fixed by retaining native whitespace instead of inferring intra-word spaces; synthetic invoice correctly recovered seven labels. Windows 11 DPI, keyboard/mouse integration and production installer still require verification. RapidOCR/ONNX Runtime and company models not installed at time of these tests; actual OCR model inference remains separate. Existing V1 source not changed. No real company files processed.

## OCR/accounting follow-up (2026-12-28)

Integrated core + latest Qt regression: **28 passed** (16 core, 6 Qt, 6 accounting). Actual RapidOCR 3.10.0 + ONNX Runtime 1.32.0 inference using hash-verified public PP-OCRv5 Korean and Chinese mobile ONNX was run on isolated synthetic images. See [OCR validation](OCR_VALIDATION.md) for exact results, profiles, reproducibility and limitations. No company inputs, no model binaries committed. Windows and installed V1 parity remain unverified.
