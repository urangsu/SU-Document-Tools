# SU OCR V1 — Codex 개발 인계서 / 설계 결정 기록(ADR) / 복구·검증 계획

> 기준일: 2026-11-04 (KST)  
> 기준 패키지: `SU_OCR_V1_ManualScroll_Menu_Fix.zip` (2026-10-23 작성)  
> 목적: Codex가 **현재 설치된 SU OCR V1을 안전하게 이어서 개발**하도록, 왜 이 구조를 선택했는지·무엇을 유지해야 하는지·무엇이 검증되지 않았는지 명확히 인계한다.  
> **중요:** 이 문서는 코드·ZIP·과거 실행 기록을 조사한 결과이며, 사용자 회사 Windows PC의 **현재 `app.py`를 직접 확인한 결과가 아니다.** 따라서 ZIP이 실제 설치되었다거나 현장 기능이 정상 작동한다고 단정하지 않는다.

---

## 0. Codex가 먼저 읽을 결론

1. SU OCR V1은 **Windows 11 / Python 3.14 / 로컬 RapidOCR + ONNX Runtime** 기반의 오프라인 한국어 OCR 도구다. 사내 PC는 외부망·패키지 설치 제약이 있으므로, 정상 동작 중인 `.venv314`, `models`, OCR 엔진을 불필요하게 바꾸지 않는다.
2. 이번 패치의 핵심은 **Acrobat Reader를 사용자가 직접 스크롤/페이지 이동**하고, SU OCR이 **활성 Reader의 화면이 안정됐을 때만** 캡처→OCR→메모리 누적하는 것이다. **프로그램이 Acrobat에 키 입력을 보내 페이지를 넘기는 방식은 의도적으로 폐기했다.**
3. 메뉴는 `파일 / 보기 / 도구 / 도움말` 네 가지로 정리한다. 보고서 OCR 시작·중지·미리보기·초기화는 `도구`, TXT·MD 내보내기는 `파일`에 둔다. 상단에 별도의 보고서 버튼 줄을 만들지 않으며 **`수정 반영` 버튼을 되살리지 않는다.**
4. 기존 단일 이미지 OCR, 이미지/파일 열기, 클립보드 `Ctrl+V`, PDF 화면 캡처 단축키 `Ctrl+Alt+O`, 창 제목 `SU OCR V1`, 화면 내부 제목 `이미지 OCR프로그램` 등은 **회귀 금지 대상**이다. 다만 설치본에서 실제 바인딩/동작은 검증해야 한다.
5. 원본 PDF 파일/DRM 데이터를 직접 읽거나 복호화하지 않는다. **사용자에게 화면으로 표시된 내용만**, 회사 정책상 허용되는 범위에서 처리한다. 숨겨진 페이지나 보이지 않는 내용을 가져오는 기능은 구현하지 않는다.
6. `SU_OCR_V1_ManualScroll_Menu_Fix.zip`은 **완성된 앱이 아니다.** 설치본의 `app.py`를 변환하는 패치와 신규 모듈/테스트만 들어 있다. Codex는 먼저 **실제 설치본의 소스·버전 마커·백업·실행 로그**를 확보해야 한다.
7. 2026-10-23 패치 적용 과정에서 `NameError: name 'patch_menu_and_sequence' is not defined`가 보고됐다. 당시 대응 기록상 PowerShell `python -c` 인용/호출 방식이 문제로 지목되었으며, **ZIP 내부에 `patch_menu_and_sequence.py` 파일 자체가 존재한다.** 이를 코드 내부 함수 누락으로 확정하면 안 된다.
8. **PP.py 전표모드 연동은 아직 완료된 기능이 아니다.** SU OCR의 안정화 후 별도 통합 단계로 진행한다. 현재 작업에서 임의로 연결하지 않는다.

## 1. 증거 수준과 버전 판정

| 항목 | 현재 확인된 사실 | 확신 수준 |
|---|---|---|
| 가장 최근에 확인된 패치 ZIP | `SU_OCR_V1_ManualScroll_Menu_Fix.zip` (2026-10-23) | 원본 ZIP 직접 확보·열람 |
| ZIP 내부 | `patch_menu_and_sequence.py`, `reader_sequence.py`, `test_reader_sequence.py`, `README.txt` | 직접 확인 |
| 선행 기반 패치 | `SU_OCR_V1_Report_Batch_Update.zip` | 원본 ZIP 직접 확보·열람 |
| 중간 버전(이전 설계) | `SU_OCR_V1_AutoReport_Menu_Fix.zip` — 자동 키 입력으로 페이지를 넘기는 **폐기된 접근** | 원본 ZIP 직접 확보·열람 |
| 회사 PC에 실제 적용된 최신 소스 | 미확인 (`app.py` 및 실제 실행 로그 필요) | 미검증 |
| 현재 프로그램 실행·Acrobat 실제 화면 감지 | 미확인 | 미검증 |
| GitHub 업로드·최신 커밋 | 이 ZIP의 GitHub 게시 여부를 입증하는 정보 없음 | 미확인 |

**우선순위:** (1) 회사 PC의 실제 `app.py`/모듈 및 백업, (2) 가장 최근에 정상 동작이 확인된 로컬 백업, (3) 본 인계서와 ManualScroll ZIP, (4) 이전 패치 ZIP. **파일명이 최신이라는 이유만으로 무조건 덮어쓰지 말 것.**

### 원본 ZIP 식별값(SHA-256)

| 파일 | 크기 | SHA-256 |
|---|---:|---|
| `SU_OCR_V1_ManualScroll_Menu_Fix.zip` | 9,831 B | `e521e159df154019d9c908f3de6fbf4357fc7d0d47d8e0568f84215539dfefb2` |
| `SU_OCR_V1_AutoReport_Menu_Fix.zip` | 12,413 B | `d2a9d279cd21bac7d53fe71abf3bd483bcc0dda808e4603adf0c760a5c9b8e38` |
| `SU_OCR_V1_Report_Batch_Update.zip` | 17,568 B | `6b863b60f1cae5b989d5410fe2ba0c5bed7b7b771893df7a7e66ccf8cf26bec6` |

> 해시값은 이 인계서 작성 시 확보한 ZIP 바이트에서 직접 계산했다. 사용자의 Downloads 파일과 같다고 가정하지 말고, 필요하면 `Get-FileHash`로 대조한다.

## 2. 왜 이런 앱을 만들었는가 — 업무 맥락과 핵심 제약

### 2.1 해결하려는 문제

- 사내 보고서·전표·표·이미지에서 한국어/숫자/한자/회계 기호를 추출하여 Excel 등으로 재활용한다.
- 사내 보안 환경 때문에 온라인 OCR 서비스나 외부 API에 문서 이미지를 보내지 않는다.
- PDF 원본 접근이 제한되거나 Acrobat에서만 화면 열람이 가능한 경우가 있어, **사용자가 이미 열람 중인 화면**을 기반으로 OCR할 수 있어야 한다.
- 여러 페이지를 수동으로 한 장씩 복사·붙여넣기 하는 반복 작업을 줄이되, 프로그램이 문서 조작 권한을 임의로 행사하지 않도록 한다.
- 화면이 작고 업무 중 병행 사용하므로 UI가 간결해야 하며, 인식 작업이 진행되는 동안 GUI가 멈추면 안 된다.

### 2.2 변경 금지 원칙(Non-negotiables)

- **Python 3.14 유지:** 3.12/3.13으로 강제 다운그레이드하거나 가상환경을 무단 재설치하지 않는다.
- **오프라인 유지:** 런타임에서 모델·패키지 자동 다운로드, 클라우드 OCR 전송, 원격 텔레메트리 추가 금지.
- **기존 기능 유지:** 단일 이미지 OCR, 클립보드 붙여넣기, 기존 단축키·OCR 후처리·표/빈칸 처리 로직을 무단 삭제하지 않는다.
- **DRM/권한 존중:** DRM 우회, PDF 복호화, 비표시 페이지 읽기, 회사 보안 통제 회피 구현 금지. 허용되지 않는 화면 캡처는 수행하지 않는다.
- **사용자 제어:** 보고서 수집의 시작·중지·문서 전환·페이지 이동은 사용자에게 있다. **Acrobat 자동 포커싱·Ctrl+PageDown 등 자동 페이지 이동을 복구하지 않는다.**
- **기존 데이터 보호:** 패치 전 백업, 사전 검증, 원자적 파일 교체, 실패 시 롤백. 수집한 OCR 텍스트는 사용자가 명시적으로 초기화하지 않는 한 보존한다.
- **작업 범위 통제:** `PP.py` 전표모드 연동, 모델 교체, 새로운 UI 프레임워크 도입은 별도 승인 없이 진행하지 않는다.

## 3. 개발 경위와 설계 변경의 이유

### 단계 A — SnapshotOCR → SU OCR V1

- SnapshotOCR v5.x를 사내 Windows/Python 3.14 환경에서 운영 가능한 로컬 OCR로 정리했다.
- `RapidOCR 3.10.0`, `onnxruntime 1.31.0`, 로컬 한국어 ONNX 모델을 사용하는 실행 기록이 있다. `smoke_ocr.py`에서 한글·숫자 인식 성공 기록이 있다.
- 설치 경로를 `%APPDATA%\Microsoft\AddIns\vsc\매크로\SU_OCR`로 옮기고 기존 가상환경과 모델을 복사해 테스트하는 방식이었다. 앱 이름은 `SU OCR V1`로 바꾸고 화면 내부 제목은 `이미지 OCR프로그램`으로 정리했다.
- 이 과정의 제목 변경 패치는 OCR 모델을 건드리지 않고 `app.py`의 문자열만 수정하도록 설계했다.

### 단계 B — `Report_Batch_Update` (연속 수집의 데이터 계층)

- 단일 OCR 결과를 덮어쓰는 방식 대신, 화면마다 텍스트를 **메모리의 `ReportBatch`**에 순서대로 누적하도록 만들었다.
- 동일 화면 지문을 중복 저장하지 않고, 다른 PDF 창 제목이 감지되면 섞이지 않도록 한다.
- TXT/Markdown 내보내기를 분리하고, 저장은 UTF-8 BOM + 임시 파일 + 교체 방식으로 처리한다.
- 초기 버전은 체크박스와 별도 버튼(모음 보기, 수정 반영, 저장, 초기화 등)을 화면에 추가했다.

### 단계 C — `AutoReport_Menu_Fix` (현재 요구와 다른 과거 실험)

- UI를 메뉴로 합치고 Acrobat 페이지를 **프로그램이 키 입력으로 자동 넘기는** 접근을 시험했다.
- 하지만 Reader의 포커스·키보드 단축키·PDF 표시 상태·사내 보안 설정에 의존한다. 다른 창에 키가 전달되거나 페이지를 잘못 넘길 위험이 있고, 화면 표시 완료 시점을 안정적으로 알기 어렵다.
- 따라서 **이 설계를 최종 목표로 사용하지 않는다.** 해당 ZIP은 역사적 비교·마이그레이션 확인용으로만 보관한다.

### 단계 D — `ManualScroll_Menu_Fix` (현재 기준)

- **사용자가 직접 스크롤하거나 다음 페이지로 이동한다.** 앱은 Reader가 포그라운드에 있을 때 화면 변화를 감지하고, 동일한 화면이 3회 연속 관측된 뒤 OCR을 큐에 등록한다.
- 한 화면 OCR이 완료됐다는 확인을 받기 전에는 다음 화면 OCR을 시작하지 않는다. 데이터 누락·중복·순서 뒤바뀜을 줄이려는 설계다.
- 기존의 추가 보고서 버튼 행, 상단 감시 체크박스, `수정 반영` UI를 제거하고 네이티브 메뉴에 통합한다.
- 최종 사용자 경험은 **시작 → Acrobat에서 직접 페이지 이동 → 화면 안정화·OCR 자동 누적 → 중지 → 미리보기/내보내기**다.

**중요한 구분:** 이 모드는 *PDF 페이지 인식기*가 아니라 *서로 다른 안정된 화면 뷰의 수집기*다. 한 화면에 두 페이지가 걸쳐 있거나 반 페이지씩 스크롤해 멈추면, 수집 결과의 한 항목이 PDF 원본의 한 페이지와 1:1 대응하지 않을 수 있다.

## 4. 설치·실행 환경과 파일 구조

```text
%APPDATA%\Microsoft\AddIns\vsc\매크로\SU_OCR\
├─ app.py                    # 실제 설치본의 Tkinter GUI / OCR 연계 핵심 (이번 ZIP에는 없음)
├─ .venv314\Scripts\python.exe # 기존 Python 3.14 가상환경
├─ models\                   # 기존 로컬 OCR 모델
├─ window_capture.py         # 활성 화면 캡처 구현 (이번 ZIP에는 없음)
├─ pdf_support.py            # 기존 PDF 관련 기능 (이번 ZIP에는 없음)
├─ reader_auto_watch.py      # 이전 'PDF 새로고침 반영' 감시 모듈
├─ report_batch.py           # 누적 결과·TXT/MD 저장
├─ reader_sequence.py        # 이번 수동 스크롤 안정화 감시 모듈
├─ test_reader_sequence.py   # 이번 패치의 6개 단위 테스트
├─ test_report_batch.py      # 선행 패치의 8개 단위 테스트
└─ [실제 실행 배치 파일]       # SU_OCR_START.bat / run_windows.bat 등 설치본 확인 필요
```

이 트리는 **기대 구조**다. 현재 설치본의 정확한 파일명과 추가 모듈은 `Get-ChildItem`로 먼저 확인한다. 이전 이전·검증 스크립트에는 `SU_OCR_START.bat` 생성 로직이 있고, 최신 패치 README는 `run_windows.bat`도 언급한다. 실제 바로가기가 어느 파일을 가리키는지 확인해야 한다.

### 알려진 로컬 OCR 구성(2026-10-20 실행 기록)

- Windows 11, Python 3.14.0, Tk 8.6
- `rapidocr==3.10.0`, `onnxruntime==1.31.0`, `Pillow==12.3.0`, `numpy==2.5.4`, `opencv-python-headless==4.14.0.94`
- 로컬 모델 예시: `ch_PP-OCRv5_det_mobile.onnx`, `korean_PP-OCRv5_rec_mobile.onnx`
- 이 값은 **당시 확인된 구성**이지, 11월 4일 회사 PC의 최신 패키지 목록을 실시간 조회한 결과는 아니다.

## 5. 실제 아키텍처 — 어떤 순서로 동작하는가

```text
사용자: 도구 > 보고서 OCR 시작 (직접 스크롤)
  │
  ▼
Tk 메인 스레드: app.py::_sequence_start()
  ├─ 기존 수집 데이터 존재 시 초기화 확인
  ├─ 단일 화면 자동 새로고침 모드와 동시 실행 방지
  └─ ReaderSequence.start() → 백그라운드 감시 스레드 시작
         │
         ▼
ReaderSequence._run()
  ├─ 현재 활성 창이 Adobe Acrobat/Reader인지 제목 확인
  ├─ _capture_visible_foreground()로 보이는 화면만 획득
  ├─ 224×224 회색조·양자화 SHA-256 지문 계산(창 제목 포함)
  ├─ 약 0.42초 간격으로 동일 지문 3회 확인
  ├─ 이미 수집한 화면 지문은 건너뜀
  └─ queue.put(('sequence_capture', Capture))
         │
         ▼
Tk 메인 스레드: app.py의 기존 이벤트 큐 폴링
  ├─ _batch_capture(): 문서 일치/중복/작업 중 여부 검사
  ├─ 기존 _put_image() 및 OCR 실행 경로로 연결 (설치본에서 호출 관계 검증 필요)
  └─ OCR 결과 완료 → _batch_finish_page()
         │
         ▼
ReportBatch.add_page(fingerprint, title, text, raw_text)
  ├─ 순번·수집 텍스트·원문·화면 지문·창 제목을 메모리에 저장
  └─ ReaderSequence.confirm(True) → 다음 화면 감시 허용
         │
         ▼
사용자: 도구 > 보고서 OCR 중지
  └─ 기존 누적 결과 유지 → 파일 > 보고서 전체 TXT·MD 저장
         └─ ReportBatch.save() → UTF-8 BOM 임시 저장 후 원자적 교체
```

### 백그라운드로 나눈 이유

- Acrobat 화면을 주기적으로 관측하는 작업과 OCR 추론은 수백 ms~수초 걸릴 수 있다. 이를 Tk 메인 이벤트 루프에서 동기 실행하면 버튼·메뉴·창 이동이 멈춘다.
- `ReaderSequence`는 `threading.Thread(daemon=True)`와 `threading.Event`를 사용해 관측·취소·OCR 완료 확인을 분리한다.
- 워커는 **Tk 위젯을 직접 수정하지 않고 `queue.Queue`로 이벤트를 전달**한다. GUI 수정은 메인 스레드에서만 해야 한다.
- `confirm(True/False)` ACK를 기다리는 **single-flight** 구조라서 이전 OCR이 완료되기 전에 다음 캡처를 누적하지 않는다.
- 사용자가 페이지를 너무 빨리 넘기면 중간 화면은 **놓칠 수 있다**. 이는 잘못된 순서의 데이터가 조용히 섞이는 것보다 낫다는 안전 우선 선택이다. 속도 최적화 시에도 무제한 큐 적재로 바꾸지 않는다.

### 현재 코드의 주요 파라미터

| 파라미터 | 값 | 이유·주의 |
|---|---:|---|
| `sample_delay` | `0.42`초 | 화면 재표시가 끝났는지 주기적으로 확인 |
| `stable_samples` | `3`회 | 일시적인 스크롤·렌더링 중간 화면을 줄임 |
| `ack_timeout` | `120.0`초 | OCR이 무한 대기하지 않도록 제한 |
| `limit` | `300`개 화면 | 비정상 무한 수집 방지 |
| fingerprint | `224×224` 회색조, 픽셀값 `//7`, SHA-256 | 작은 화면 변화를 완화하고 중복 화면을 거름. **실제 PDF 페이지 식별자는 아님** |
| 누적 데이터 | 프로세스 메모리 | 디스크 자동 저장/외부 전송 방지. **앱 종료 전 수동 저장 필수** |

## 6. 파일별 책임과 수정 경계

| 파일 | 역할 | Codex 수정 시 주의 |
|---|---|---|
| `app.py` | Tk GUI, 메뉴, 큐 이벤트, OCR 시작/완료, 단축키 | **실제 설치본을 먼저 확보**. 기존 전체 소스를 ZIP의 과거 코드로 대체 금지 |
| `reader_sequence.py` | 활성 Reader의 안정된 화면 관측, 중복 방지, ACK 대기 | 사용자 입력·Acrobat 자동 페이지 넘김 코드 추가 금지. UI 직접 접근 금지 |
| `reader_auto_watch.py` | 기존 단일 화면 `PDF 새로고침 반영` | 보고서 연속 수집과 동시 실행 금지. 과거 기능 삭제 금지 |
| `window_capture.py` | 현재 활성 창 화면의 캡처 구현 | 보안 정책·영역·창 식별 확인. 원본 PDF나 숨긴 화면 읽기로 변경 금지 |
| `report_batch.py` | 수집 레코드, 문서 혼합 방지, TXT/MD 내보내기 | 데이터 손실·순서 변경·중복 저장 방지. 기존 파일 포맷 회귀 테스트 |
| `patch_menu_and_sequence.py` | 설치본의 특정 버전 문자열을 검증해 최소 변경·백업·테스트·롤백 | 일반적인 새 소스 파일이 아니라 **일회성 마이그레이션 도구**. 버전 불일치 시 강행 금지 |
| `test_reader_sequence.py` | 감시기 단위 테스트 6개 | FakeAcrobat 기반. 실제 Reader/DRM 검증을 대체하지 않음 |
| `test_report_batch.py` | 누적/내보내기 단위 테스트 8개 | 기존 ReportBatch 기능 보호 |

### `patch_menu_and_sequence.py`의 정확한 동작

- 설치 위치의 `app.py`와 `.venv314\Scripts\python.exe` 존재 여부 확인.
- `SU_OCR_BATCH_REPORT_V1`, `PDF_AUTO_WATCH_V1` 등 **선행 패치 마커** 검사.
- 원본의 예상 문자열이 정확히 한 번 나오는지 검사하고, 불일치 시 **변경하지 않고 중단**.
- `SU_OCR_MENU_AUTO_SEQUENCE_V1`이 이미 있는 설치본은 과거 자동 페이지 이동 메뉴에서 수동 스크롤 메뉴로 **분기 변환**.
- `SU_OCR_MANUAL_SCROLL_V1`이 있으면 `app.py`는 이미 변환된 것으로 보고 재변환하지 않음.
- 새 `reader_sequence.py`·`test_reader_sequence.py`를 설치하고 모든 Python 소스에 `ast.parse` 문법 검사.
- 기존 파일을 `backup_before_auto_report_YYYYMMDD_HHMMSS`에 보관(폴더명에 `auto_report`가 남아 있으나 최신 수동 스크롤 패치에서도 동일하게 사용).
- 임시 파일 교체 후 설치본 가상환경으로 `test_reader_sequence`, `test_report_batch` 실행. 실패 시 바꾼 파일을 원래 바이트로 복구.

**주의:** 이 방식은 특정 버전의 `app.py` 구조와 문자열에 강하게 의존한다. Codex는 마커만 믿지 말고 실제 함수·메뉴·이벤트 처리 코드가 서로 일치하는지 검사해야 한다. 기존 패치의 분기 처리만으로 모든 과거 버전이 완벽히 변환된다고 보장하지 않는다.

## 7. 의도된 UI와 사용자 작업 흐름

| 메뉴 | 항목 | 동작 |
|---|---|---|
| 파일 | 이미지·PDF 열기 `Ctrl+O` | 기존 이미지/PDF 입력 |
| 파일 | PDF 직접 열기 | 기존 PDF 열기 기능 |
| 파일 | 현재 OCR 텍스트 저장 | 현재 편집기 텍스트 저장 |
| 파일 | 보고서 전체 TXT·MD 저장 | 메모리에 누적된 모든 화면 OCR 내보내기 |
| 파일 | 종료 | 기존 종료 로직 |
| 보기 | PDF 새로고침 반영 | 기존 단일 화면 자동 갱신, 보고서 수집과 상호 배타적 |
| 도구 | 보고서 OCR 시작 (직접 스크롤) | 사용자 직접 페이지 이동 기반 수집 시작 |
| 도구 | 보고서 OCR 중지 | 감시 중단, 기존 누적 결과 보존 |
| 도구 | 수집한 전체 텍스트 보기 | 메모리 누적 텍스트 미리보기 |
| 도구 | 보고서 수집 초기화 | 확인 후 누적 결과 삭제 |
| 도움말 | 열린 PDF 화면 인식 방법 | 기존 안내 |

**절대 복구하지 말 UI:** 별도의 보고서 시작/중지 버튼 행, 상단 별도 체크박스 행, `수정 반영` 버튼, 기능 중복 메뉴 항목. 필요 기능은 위 메뉴 안에서 간결하게 제공한다.

### 권장 사용자 안내 문구

- 시작: “보고서 OCR 수집 시작. Acrobat에서 직접 페이지를 이동하세요. 화면이 안정되면 인식합니다.”
- 누적: “N개 화면 수집 완료. 다음 페이지로 직접 이동하세요.”
- 중지: “수집 중지. 기존 N개 화면의 텍스트가 유지됩니다. 저장 후 종료하세요.”
- 실패: 오류 원인과 이미 수집한 항목 수를 구분하여 표시하고, 완료로 오인하게 만들지 않는다.

## 8. 기존 기능과 품질 기준

### 반드시 유지할 기존 경로

- 이미지 파일 열기 및 클립보드 이미지 `Ctrl+V` 붙여넣기.
- 기존 `Ctrl+Alt+O` 단일 PDF 화면 OCR 경로. 단, 회사 PC에서 실제 핫키가 정상 동작하는지는 회귀 테스트 필요.
- 한국어·영어·숫자 인식, 회계 기호(`△`, `▲`의 음수 표기 등), 한자(예: 比/美/日/社/向) 처리와 표/빈칸 정렬에 대한 기존 후처리.
- 기존 `SU OCR V1` 창 제목, `이미지 OCR프로그램` 화면 내부 제목, 한국어 메뉴/상태 문구.
- 로컬 모델 파일, 기존 Python 3.14 가상환경, 기존 단축키·클립보드·OCR 결과 복사 동작.
- 프로그램 창을 작게 쓰거나 최소화해도 다른 앱의 사용자 조작을 방해하지 않는 동작. 최소화/펼치기 UI의 **구현 완료 여부는 설치본에서 확인**.

### 별도 범위로 남겨둘 항목

- `PP.py`의 전표모드 ON 이벤트로 SU OCR 자동 실행/연동: **미완료 후속 과제**. 독립 OCR 안정화 후 별도 인터페이스 계약을 설계한다.
- OCR 모델 교체·추가 패키지·UI 전면 재작성: 현재 장애 수정과 회귀 검증이 먼저다.
- 실제 PDF 페이지 번호 추출: 현재 방식은 수집 순번만 부여한다. 원본 PDF 메타데이터 접근 없이 정확한 페이지 번호를 보장할 수 없다.

## 9. 오류 이력과 원인 분리

### 9.1 2026-10-23: `NameError: name 'patch_menu_and_sequence' is not defined`

보고된 현상:

```text
NameError: name 'patch_menu_and_sequence' is not defined
패치 적용 실패. 출력된 오류를 확인하세요.
```

- 실제 ZIP에는 **`patch_menu_and_sequence.py`라는 파일**이 있으며, 이 파일의 실행 진입점은 `if __name__ == '__main__': main()`이다.
- 이전 대응 기록은 **PowerShell 안의 Python `-c` 인용·호출 방식**을 원인으로 보았다. 정확한 당시 명령 전체가 없으므로 확정된 재현 원인이라고 단정하지 않는다.
- 대응: ZIP을 Python `zipfile`로 압축 해제한 뒤 **`patch_menu_and_sequence.py`를 파일 경로로 직접 실행**한다. 파일 이름을 Python 변수/함수처럼 `-c`에서 호출하지 않는다.
- Codex는 **실제 명령·전체 traceback·종료 코드·변경 전후 파일 해시**를 확보한 뒤, 설치본이 부분 적용되었는지 확인해야 한다.

### 9.2 이전 경로·PowerShell 오류

- 회사 PC는 한국어 경로, 사용자 프로필 경로, `.venv314` 경로가 포함되어 있어 작업 디렉터리·따옴표·상대 경로 문제를 경험했다.
- 압축 해제 시 Windows PowerShell의 `Expand-Archive` 대신 Python `zipfile` 사용을 권장한 기록이 있다. 이번 ZIP의 멤버 이름은 ASCII로 구성되어 있다.
- 이전 `SU_OCR_이전_검증.ps1`은 설치 대상 폴더가 이미 존재하면 덮어쓰지 않도록 설계됐다. **기존 설치본에 이전 스크립트를 재실행해 덮어쓰려고 하지 않는다.**

### 9.3 이번 코드에서 Codex가 우선 점검할 잠재 위험

| 우선순위 | 위험 | 확인·수정 기준 |
|---|---|---|
| P0 | **설치본의 실제 버전 미확인** | `app.py`의 마커, 메뉴 함수, 큐 이벤트, 기존 백업을 확인하기 전 설치 금지 |
| P0 | **문자열 기반 변환의 취약성** | `transform()`의 각 분기와 현재 설치본이 맞는지 검사. 예상 문자열 없으면 강제 `replace` 금지 |
| P0 | **실제 Reader/사내 DRM 미검증** | 정책상 허용된 테스트 문서로 포그라운드 감지·화면 캡처·OCR을 별도 실기 검증 |
| P1 | **화면 지문 충돌·과도한 중복 제거** | 서로 다른 페이지가 비슷한 레이아웃일 때 누락 여부 검증. 페이지 지문은 실제 페이지 ID가 아님 |
| P1 | **빠른 수동 페이지 이동 시 누락** | OCR 완료 전 다음 페이지로 넘어가면 중간 화면이 수집되지 않을 수 있음. 완료 표시/안내 보강 |
| P1 | **중지 시점과 진행 중 OCR 완료의 경합** | 중지 후 늦게 완료된 결과가 누적되는지, 큐에 남은 이미지가 정리되는지 테스트 |
| P1 | **다른 문서·창 전환 검출** | 창 제목 변경/Reader 창 여러 개/포커스 이탈/오탐 상황에서 기존 수집을 오염시키지 않는지 검증 |
| P1 | **저장 전 종료 시 데이터 손실** | 현재 메모리 전용 구조. 자동 영구 저장을 몰래 추가하지 말고 종료 경고·사용자 확인 검토 |
| P2 | **상태 문구의 `쪽`과 실제 `화면` 혼용** | UI에서 수집 화면 수를 정확히 표현. 실제 PDF 페이지 수로 오해시키지 말 것 |
| P2 | **내부 구현에 직접 결합** | GUI에서 `reader_sequence._thread` 직접 접근하는 부분은 상태 API로 캡슐화할 여지 있음 |

## 10. 테스트 결과 — 직접 실행한 것과 실행하지 못한 것

### 10.1 이번 인계서 작성 환경에서 확인

- ZIP 3종 압축 파일 열기 및 멤버 열람: **성공**.
- ZIP 내부 Python 파일 전체 `ast.parse` 문법 검사: **성공**.
- `test_report_batch.py` 8개: **통과** (원본 `report_batch.py` 사용, 로컬 Python 환경).
- `test_reader_sequence.py` 6개: **통과** (Windows 전용 `window_capture`·`reader_auto_watch` 모듈은 최소 테스트 더블로 대체한 격리 실행). 따라서 **실제 Windows 캡처 성공을 의미하지 않는다**.
- 패치 README에 적힌 Tk GUI 모의 통합 테스트 2화면 성공은 **당시 패키지 설명의 주장**이며 이번 환경에서 재현하지 못했다.

### 10.2 아직 검증하지 못한 것

- 회사 Windows PC에 ZIP이 실제 설치됐는지, `app.py`가 어떤 상태인지.
- `.venv314`로 `patch_menu_and_sequence.py`를 설치본에 적용하고 회귀 테스트까지 통과하는지.
- 실제 Acrobat Reader/Pro 창 제목 인식, 사내 DRM 화면 캡처 허용 여부, 한 페이지 맞춤/스크롤 동작.
- `Ctrl+V`, `Ctrl+Alt+O`, 단일 이미지 OCR, 메뉴 항목, 전체 GUI 반응성, 저장/롤백을 실제 PC에서 검증하는 과정.
- GitHub에 이 최신 패치가 커밋/푸시되었는지.

**Codex의 보고 원칙:** “문법 검사 통과”, “단위 테스트 통과”, “실제 Windows GUI 통과”, “사내 DRM 문서 검증”을 서로 다른 상태로 표시한다. 테스트하지 않은 기능을 완료라고 쓰지 않는다.

## 11. Codex 실행 순서 (안전 우선)

### Phase 0 — 진단만 수행 (원본 수정 금지)

1. 실제 설치 경로와 실행 바로가기의 대상 확인.
2. `app.py`, `reader_sequence.py`, `report_batch.py`, `reader_auto_watch.py`, `window_capture.py`, `pdf_support.py`, 테스트 파일 및 이전 백업 목록 확인.
3. `app.py`의 `SU_OCR_BATCH_REPORT_V1`, `PDF_AUTO_WATCH_V1`, `SU_OCR_MENU_AUTO_SEQUENCE_V1`, `SU_OCR_MANUAL_SCROLL_V1` 마커 검색.
4. `app.py`의 메뉴 구성, `_sequence_start`, `_sequence_stop`, `_batch_capture`, `_batch_finish_page`, `_poll_queue`(실제 함수명 확인), `_close` 호출 관계 분석.
5. 설치본 가상환경의 Python 버전, 모듈 import, `smoke_ocr.py` 결과 확인. **온라인 설치는 하지 않음**.
6. 실행 오류가 있다면 전체 traceback, 재현 단계, 실행 명령, 로그, 실제 수정된 파일 목록을 수집.
7. `ManualScroll` 패치가 미적용/부분 적용/완전 적용 중 어느 상태인지 판정한 뒤, **수정 계획과 예상 변경 파일을 먼저 제시**.

### Phase 1 — 최소 수정 및 회귀 방지

1. 문제 재현 테스트부터 작성한다. 사용자의 실제 업무 데이터를 테스트 저장소에 넣지 않는다.
2. 기존 `app.py`를 보존하고, 필요한 최소 변경만 적용한다. `app.py` 전체 교체 금지.
3. OCR 엔진·모델·기존 핫키·단일 OCR 경로를 유지한다.
4. ReaderSequence의 **단일 작업 ACK / UI 큐 / stop 이벤트 / 문서 혼합 방지 / 300개 제한**을 유지한다.
5. 수동 스크롤 UX와 메뉴 중복 제거를 검증한다.
6. 변경 전후 diff와 테스트 로그를 제출하고, 원래 상태로 복원하는 방법을 함께 제공한다.

### Phase 2 — 실기 검증 (허용된 테스트 문서만)

- Reader 첫 화면 정지 → OCR 1개 누적.
- 사용자가 다음 페이지 이동 → 2개째 누적, 순서 일치.
- 같은 화면 재방문 → 중복 누적되지 않음.
- 화면 중간 스크롤에서 정지 → **한 화면이 한 페이지가 아니라는 한계**를 UI가 정확히 안내.
- 다른 문서 전환 → 기존 결과 보존, 자동 혼합 금지.
- OCR 처리 중 중지 → 교착/충돌 없이 중단, 결과 보존.
- 파일 > TXT/MD 내보내기 → UTF-8 한글·숫자·회계 기호·구분자 정상.
- 기존 `Ctrl+V`, `Ctrl+Alt+O`, 단일 OCR, 창 제목, 도움말 정상.
- 회사 정책상 화면 캡처가 불허되는 문서에서는 **우회하지 않고 중단**.

## 12. 패치 실행 방법(Windows PowerShell 5.1, **사전 진단 후에만**)

> **아래 명령은 실제 설치본을 수정한다.** Codex는 Phase 0 진단을 먼저 끝내고 사용자에게 적용 여부를 확인받는다. 이미 최신 패치가 적용된 상태라면 재설치가 필요하지 않을 수 있다. 원본 ZIP이 Downloads에 있다는 가정하에 작성했다.

```powershell
$ErrorActionPreference = 'Stop'
$root = Join-Path $env:APPDATA 'Microsoft\AddIns\vsc\매크로\SU_OCR'
$zip  = Join-Path $env:USERPROFILE 'Downloads\SU_OCR_V1_ManualScroll_Menu_Fix.zip'
$py   = Join-Path $root '.venv314\Scripts\python.exe'
$temp = Join-Path $env:TEMP 'SU_OCR_ManualScroll_Menu_Fix'

if (-not (Test-Path -LiteralPath $root -PathType Container)) { throw "SU OCR 설치 폴더 없음: $root" }
if (-not (Test-Path -LiteralPath $zip -PathType Leaf)) { throw "패치 ZIP 없음: $zip" }
if (-not (Test-Path -LiteralPath $py -PathType Leaf)) { throw "Python 3.14 가상환경 없음: $py" }

# 원본 보존: 패치 자체도 백업을 생성하지만, 우선 별도 소스 사본 확보.
$backup = Join-Path $root ('manual_precheck_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
New-Item -ItemType Directory -Path $backup -Force | Out-Null
foreach ($name in @('app.py','reader_sequence.py','test_reader_sequence.py')) {
    $src = Join-Path $root $name
    if (Test-Path -LiteralPath $src -PathType Leaf) {
        Copy-Item -LiteralPath $src -Destination $backup -ErrorAction Stop
    }
}

New-Item -ItemType Directory -Path $temp -Force | Out-Null
# PowerShell 내부 Python -c 함수 호출을 피한다.
& $py -m zipfile -e $zip $temp
if ($LASTEXITCODE -ne 0) { throw 'ZIP 압축 해제 실패' }

$patch = Join-Path $temp 'patch_menu_and_sequence.py'
if (-not (Test-Path -LiteralPath $patch -PathType Leaf)) { throw "패치 스크립트 없음: $patch" }

# Phase 0 진단 및 적용 승인 후에만 다음 두 줄 실행:
& $py -X utf8 $patch
if ($LASTEXITCODE -ne 0) { throw '패치 실패: 전체 출력 및 자동 롤백 여부 확인' }
```

**주의:** 위 스크립트의 마지막 실행 줄은 예시일 뿐이다. Codex는 설치본과 ZIP의 선행 버전 조건을 확인하지 않은 채 자동 실행하지 않는다. 원본 `Report_Batch_Update`가 적용되지 않았다면 최신 패치는 의도적으로 중단하도록 작성되어 있다. `AutoReport_Menu_Fix`를 선행 설치할 필요는 없으며, 폐기된 자동 페이지 이동 버전을 임의로 적용하지 않는다.

### 기본 진단 명령(읽기 전용)

```powershell
$root = Join-Path $env:APPDATA 'Microsoft\AddIns\vsc\매크로\SU_OCR'
Get-ChildItem -LiteralPath $root -File | Select-Object Name,Length,LastWriteTime
Select-String -LiteralPath (Join-Path $root 'app.py') -Pattern 'SU_OCR_BATCH_REPORT_V1','PDF_AUTO_WATCH_V1','SU_OCR_MENU_AUTO_SEQUENCE_V1','SU_OCR_MANUAL_SCROLL_V1'
& (Join-Path $root '.venv314\Scripts\python.exe') --version
Get-FileHash -Algorithm SHA256 (Join-Path $env:USERPROFILE 'Downloads\SU_OCR_V1_ManualScroll_Menu_Fix.zip')
```

### 수동 복구 원칙

1. SU OCR 종료 → 적용 시 생성된 `backup_before_auto_report_YYYYMMDD_HHMMSS` 및 별도 사전 백업 확인.
2. 백업 안의 `app.py`, `reader_sequence.py`, `test_reader_sequence.py`를 **변경 대상과 1:1로 비교**한 후 복구한다. 패치 전 없던 파일은 백업에 없을 수 있으므로 원래 존재 여부를 기준으로 처리한다.
3. 다른 시점의 모델/가상환경/전체 폴더를 무차별 복원하지 않는다.
4. 재실행 전 `ast.parse`와 로컬 단위 테스트를 확인한다.

## 13. 개선 작업의 우선순위

**P0 — 우선 완료:** 실제 설치본 확보, NameError/실행 실패 재현, 선행 패치 상태 판정, GUI 기동 확인, 원본 보존, 회귀 테스트.

**P1 — 안정성:** Reader 창/문서 판별 정확도, 중복/누락·빠른 페이지 이동 처리, 취소 시 남은 큐·이미지 정리, OCR 실패 후 결과 보존, 사용자 상태 메시지 일관화.

**P2 — UX·성능:** 불필요한 화면 캡처·해시 비용 절감, 감시 지연 튜닝, 상태 전환의 즉시 반응, 메뉴 단순화, 스크롤 수집 안내 보강. 단, OCR 정확도와 안전성을 희생하지 않는다.

**범위 외:** PP.py 자동 실행 연동, 모델 전면 교체, PDF 암호·DRM 우회, 회사 보안정책 회피, 클라우드 OCR 전환.

## 14. Codex 작업 결과물의 완료 정의(Definition of Done)

- [ ] 실제 설치본의 현재 버전과 실패 원인을 **증거 기반**으로 판정했다.
- [ ] 기존 소스·모델·가상환경을 보존하고, 변경 파일 목록과 diff를 제시했다.
- [ ] `Ctrl+V`, `Ctrl+Alt+O`, 단일 이미지 OCR, 기존 OCR 후처리 및 UI 제목 회귀 없음.
- [ ] 메뉴 네 종류와 수동 스크롤 보고서 OCR 흐름이 요구대로 동작한다.
- [ ] 프로그램이 Acrobat 페이지를 **자동으로 넘기거나 다른 앱에 키를 보내지 않는다**.
- [ ] 백그라운드 워커가 Tk를 직접 건드리지 않고, 중지/실패/문서 전환 시 누적 데이터가 보호된다.
- [ ] 6개 ReaderSequence 테스트, 8개 ReportBatch 테스트 및 설치본의 기존 테스트가 통과했다.
- [ ] 회사 Windows/Reader 실기 검증 여부를 별도로 표시했다. 미검증이면 미검증이라고 명시했다.
- [ ] 적용·실행·롤백 명령을 제공했다. 기존 Git 저장소가 있다면 브랜치/커밋/푸시 여부를 실제 확인해 보고했다.

## 15. Codex에 그대로 전달할 최초 지시문

```text
SU OCR V1 개발을 이어서 진행해줘. 첨부한
'SU_OCR_V1_Codex_인계서_20261104.md'를 최상위 요구사항 및
설계 결정 기록으로 읽고, 원본 ZIP 세 개의 README와 실제 코드를 확인해.

가장 최근 기준은 SU_OCR_V1_ManualScroll_Menu_Fix.zip이다.
그러나 이 ZIP은 전체 앱이 아니라 기존 Windows 설치본을 수정하는 패치다.
따라서 현재 PC의 app.py 및 관련 모듈, 실행 바로가기, .venv314,
백업과 에러 로그를 먼저 확인해야 한다.

1. 첫 단계는 읽기 전용 진단만 수행해. 설치·패치·pip 설치·모델 교체 금지.
2. 현재 설치 상태를 미적용/부분 적용/완전 적용으로 판정하고,
   NameError 및 다른 실행 오류의 정확한 원인을 재현 가능한 증거로 제시해.
3. 사용자 직접 스크롤 + 안정 화면 OCR 누적 구조를 유지해.
   Acrobat 자동 키 입력/페이지 이동은 복구하지 마.
4. 기존 Ctrl+V, Ctrl+Alt+O, 단일 OCR, 한글·회계 기호 후처리,
   Python 3.14, 로컬 모델, 파일/보기/도구/도움말 메뉴를 보존해.
5. 변경 전에 영향 범위, 테스트 계획, 롤백 계획을 제시하고
   변경 후 실제 실행 결과와 미검증 항목을 구분해서 보고해.
6. PP.py 전표모드 연동은 아직 범위 밖이니 손대지 마.
7. 회사 업무 데이터/모델/가상환경을 외부로 업로드하거나
   보안 통제를 우회하지 마.

우선 실제 설치본과 ZIP 간 차이 분석표, 원인 후보별 검증 결과,
최소 수정 계획부터 제시해줘. 실제 수정은 그 다음 단계에서 진행해.
```

---

## 부록 A. 인계용 패키지 구성과 출처

이 인계서와 함께 제공하는 `SU_OCR_V1_Codex_인계패키지_20261104.zip`에는 다음이 포함된다.

```text
SU_OCR_V1_Codex_인계서_20261104.md
README_FIRST.txt
SHA256SUMS.txt
original_archives/
  SU_OCR_V1_ManualScroll_Menu_Fix.zip     # 현재 기준 패치
  SU_OCR_V1_Report_Batch_Update.zip       # 선행 기반 패치·모듈 참고
  SU_OCR_V1_AutoReport_Menu_Fix.zip       # 폐기된 자동 페이지 이동 접근의 역사적 참고
```

**포함되지 않은 것:** 사용자 PC의 현재 `app.py`, `.venv314`, `models`, 실제 Acrobat/DRM 문서, 개인·사내 업무 데이터, Git 커밋. 따라서 이 패키지만으로 완전한 실행 앱을 재현할 수 없다.

## 부록 B. 향후 Codex가 사용자에게 요청할 최소 정보

- 설치본 `app.py` 및 주요 `.py` 모듈(회사 보안 정책에 따라 공유 가능한 범위에 한함).
- 현재 프로그램 실행 시 전체 traceback과 사용한 명령.
- 바탕화면 SU OCR V1 바로가기의 대상 경로.
- `SU_OCR` 폴더 내 최신 백업 디렉터리 목록과 패치 적용 로그.
- 허용된 테스트용 샘플 문서/스크린샷 또는 합성 테스트 데이터. **실제 기밀 문서를 임의로 업로드하지 않는다.**

---

**문서의 한계:** 소스에 쓰인 기능명·상태 문구·마커·테스트는 직접 확인했지만, 회사 PC의 현재 실행 상태는 확인하지 못했다. Codex는 이 인계서를 *요구사항과 근거*로 사용하고, 실제 설치본을 *최종 구현 상태의 진실원천*으로 취급해야 한다.
