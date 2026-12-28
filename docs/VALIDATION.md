# 0.5 검증 범위

- Filee 원본 9b9653c에 패치를 적용해 .NET SDK 10.0.405로 win-x64 self-contained publish 성공. 관리 코드 시험에서 기본 설정을 로드하고 Ctrl+좌/우, 일반 좌/우, Ctrl+드래그를 주입해 클릭 2건과 드래그 1건을 확인했습니다. PDF와 이미지 프로필에 SU 도구 네 개를 확인했습니다. Windows의 실제 SharpHook이나 탐색기, ECM 시스템을 실행한 시험은 아닙니다.
- Linux Qt offscreen과 Python 테스트 47건 통과. Filee에서 호출한 모드의 TXT 작업, 툴바 재배치·재실행 복원, PDF 범위 분리 및 재병합, 부분 인식 좌표 복원, 페이지별 Excel을 포함합니다.
- 3장 합성 스캔 PDF의 1·3페이지에서 선택한 금액만 실제 RapidOCR로 추출해 P001, P003 시트를 확인했습니다. 전체 OCR에서는 3장 모두 제목·금액을 확인했습니다. 원형 메뉴에서 별도 PNG의 합계금액 3,265,900을 TXT로 추출했습니다. 합성 계산서에서 31개 영역의 공백 제외 일치를 재확인했습니다. 실제 사내 문서 정확도 보증은 아닙니다.

# 0.4 검증 범위

Linux Qt offscreen에서 39개 테스트 통과. 사용자별 메뉴 등록·해제는 모의 winreg로 검사했습니다. Qt 로컬 소켓에서 한글과 공백이 있는 경로 두 개를 묶어 원형 툴바를 여는 동작을 검증했습니다. Windows 명명된 파이프는 실기 검증 대상입니다. Rayful 메뉴 이름 매칭, 단일 파일 전달, 다중 파일 거절 및 사용자 확인 분기를 검사했습니다. 실제 등록은 하지 않았습니다.

Windows 인수 시 일반에서 메뉴를 켜고 앱 종료 후 일반 PDF를 우클릭하여 추가 옵션 표시에서 SU 명령이 보이는지 확인합니다. 앱이 실행 중일 때도 다른 파일로 반복하고 원형 툴바 중앙에 표시되는 파일을 확인합니다. 설정을 끄고 SU 항목만 사라지는지 확인합니다. ECM은 승인된 시험용 문서로만 팝업과 등록 취소, 실제 완료 상태를 검증합니다.

# 0.3 검증 범위

Linux Python 3.12, Qt 6.10.2 offscreen에서 합성 자료로 35개 테스트가 통과했습니다. 원형 메뉴 클릭, 여러 파일 대기열, 붙여넣기 검토, 혼합 PDF 강제 OCR, 확대 좌표 복원, 재인식 일치·불일치, ECM 취소·확인 분기를 포함합니다. Windows 입력과 ECM 객체는 모의 테스트입니다. [실제 모델 시험](OCR_VALIDATION.md)도 별도로 수행했습니다.

## 사내 Windows 인수 확인

- 승인된 PC에서 일반 실행과 백그라운드 실행을 각각 확인하고 트레이에서 창을 복원합니다.
- 탐색기에서 가상 문서로 Ctrl+클릭, 여러 파일 선택, 조합 변경 및 끄기를 확인합니다. 다른 창에서 호출했을 때 이전 선택이 재사용되지 않아야 합니다.
- 승인된 시험 자료로 모델과 글꼴을 설정하고 일괄 추출, 완료 알림, 취소, 동일 이름 충돌, Excel 검산 및 검색 PDF의 한글 위치를 확인합니다.
- ECM 시험 환경에서만 등록 메뉴 확인, 취소 시 미전송, 승인 후 실제 문서번호와 필수 분류값을 확인합니다. 메뉴가 없는 PC에서는 파일 위치만 열려야 합니다. 회사 정책이 금지하는 문서는 처리하지 않습니다.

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
