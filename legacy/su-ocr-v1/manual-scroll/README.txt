SU OCR V1 — menu + direct manual scroll capture patch (repacked for Windows)

Correction: User starts report collection in Tools menu, then manually scrolls
or advances pages in Acrobat Reader. This program DOES NOT send navigation keys.
After the visible Reader image becomes stable for >=3 snapshots, SU OCR captures
and OCRs it. On successful OCR the screen content is accumulated in memory.
Stop and export through menus. Already captured visible screens are deduplicated.

Requirements: prior SU_OCR_V1_Report_Batch_Update installed in SU OCR.
Compatible with earlier AutoReport_Menu_Fix if it was already installed.
Original installation's .venv314 and models remain unchanged.

Zip members are ASCII named to avoid PowerShell Expand-Archive Unicode issues.
Use the Python zipfile extraction method supplied in ChatGPT.

Caution: This records distinct STABLE SCREEN VIEWS, not verified physical PDF
page numbers. Use Acrobat One Page/Fit Page and advance ONE PAGE AT A TIME.
If slowly scrolling partway and stopping, partial viewports may be counted as
separate screens and text may repeat. The PDF is never decrypted/read as bytes.
Company restrictions on screen capture still apply.

Tests: test_reader_sequence.py (6 scenarios), test_report_batch.py (8 scenarios),
Tk GUI mock integration two screens. Actual company Windows Reader not tested.
TXT/Markdown output uses existing report_batch.py.
