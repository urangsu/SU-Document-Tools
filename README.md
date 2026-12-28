# SU Document Tools (0.5.0)

기획재무 Windows 업무용 오프라인 문서 변환·OCR 검토 도구. 기존 SU OCR V1은 원상태로 보존하며, 이 프로젝트는 **별도 독립 프로토타입**입니다. 회사 문서·모델·실제 인식 결과는 저장소에 포함하지 않습니다.

## Windows 기본 앱 · SU Filee

[Windows 실행 방법](native/START-KO.md) · [원본 Filee 고정 버전](https://github.com/KnifeLemon/Filee/tree/9b9653ccd1a894c733f452b8b487d6acc26b9ea5)

- Windows용 배포 ZIP의 Start-SU-Filee.cmd가 기본 실행 경로입니다. 원본 C# / Avalonia 앱과 SharpHook 입력 처리를 유지합니다. 기존 변환, 앞뒷면 툴바와 편집기를 사용하고, SU OCR·TXT·Excel·ECM 작업은 별도 Python 도구 창으로 전달합니다. SU 창은 Filee에서 열 때 중복 전역 마우스 단축키를 등록하지 않습니다.
- 소스 저장소에는 Windows 실행 파일 대신 고정한 원본에 적용하는 [패치](native/filee-su.patch)를 관리합니다. 개발용 Windows PC에서 Git, .NET 10 SDK, 승인된 NuGet 의존성이 준비된 경우 깨끗한 작업본에서 `.\native\build.ps1`을 실행합니다. 빌드는 원본을 다운로드해 패치를 적용하고 입력 테스트를 거쳐 Filee 폴더에 배포합니다. 이 과정은 설치된 사내 앱의 실행 단계와 별개입니다.
- PDF 분리 및 Excel 내보내기를 포함한 SU 전용 도구는 아래 Python 환경을 사용합니다. 문서 OCR → 전체 · 부분 OCR에서 페이지 범위를 비우면 전체, `1,3-5`처럼 쓰면 선택 페이지만 읽습니다. 미리보기에서 지정한 영역은 모든 선택 페이지의 같은 비율 위치에 적용합니다. 텍스트가 있는 페이지도 OCR을 켜면 전체를 다시 인식합니다. Excel의 P001 등은 원본 페이지 번호입니다. TXT·Excel·JSON을 페이지별 별도 파일로 저장할 수 있습니다.
- SU 파일 변환 → PDF 분리에서 한 페이지씩 또는 쉼표로 구분한 범위별로 분리합니다. 서로 겹치는 범위는 지원하지 않습니다. 묶음 작업 중 오류가 생기면 먼저 완성한 파일은 남습니다.
- Filee의 기존 외부 연결 기능까지 차단한 제품은 아닙니다. 아래 로컬 보안 설명은 SU Python 도구 범위입니다.

## 0.5 · Python 도구 설치 및 독립 실행

1. 회사 승인 wheelhouse에 Qt, RapidOCR, ONNX Runtime 및 탐색기 연동용 pywin32와 의존 패키지를 준비합니다. 별도 가상환경을 만든 뒤 프로젝트 루트에서 아래 명령으로 설치합니다. 기존 SU OCR V1 설치와 모델을 덮어쓰지 않습니다.

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --no-index --find-links C:\ApprovedWheelhouse --no-build-isolation ".[qt,ocr,explorer]"
   .\launch_windows.cmd
   ```

2. **문서 OCR**에서 [승인 모델 JSON](docs/OCR_VALIDATION.md)과 한글 검색 PDF용 TTF를 선택합니다. 모델과 글꼴 경로, 단축키를 사용자별 Qt 설정에 저장합니다. 일반 텍스트 PDF와 DOCX 추출은 모델 없이 가능합니다.
3. 독립 실행한 Qt 화면은 Ctrl+우클릭이 초기값입니다. 기존에 저장한 조합은 유지됩니다. 원형 툴바 → 마우스 단축키에서 변경하며 감지 횟수를 확인할 수 있습니다. 이 화면의 문서·이미지·PDF 구성은 각각 3~10개 작업으로 편집하고 순서를 바꿉니다. Filee 본체의 툴바 설정과는 별개입니다.
4. 원형 메뉴에서 클릭 또는 방향키와 Enter로 선택합니다. 가운데와 Esc는 닫기입니다. 여러 파일을 지정해 TXT, JSON, Excel, 검색 PDF를 만들면 저장할 폴더를 한 번 고르고 파일별로 처리합니다. 앱 안에서 Ctrl+V로 승인된 이미지를 붙여넣어 메모리에서 검토할 수도 있습니다.
5. **백그라운드로**를 누르거나 다음 실행부터 `launch_windows.cmd --background`를 사용합니다. 트레이에서 열기, 원형 메뉴, 종료를 선택합니다. 트레이가 없으면 최소화합니다. 창의 X는 종료이며 작업 도중에는 종료가 보류됩니다. 재부팅 후 대기열은 복원되지 않습니다. Tk 대체 화면에서는 Qt 전용 기능을 사용할 수 없습니다.

### 탐색기 우클릭 메뉴

Qt 앱에서 **일반 → 추가 옵션 표시에 ‘SU Document Tools로 변환’ 추가**를 켜세요. 파일 우클릭 → Windows 11의 추가 옵션 표시(Shift+F10) → SU Document Tools로 변환을 선택하면 커서에 원형 툴바가 열립니다. 지원하는 로컬 파일을 선택하세요. Windows 11 최상위 메뉴는 대상에 포함되지 않습니다.

- 명시적으로 켤 때 현재 사용자의 `HKCU\Software\Classes\*\shell\SU.DocumentTools.Convert`에 등록합니다. 같은 설정을 끄면 해당 설치의 항목을 지웁니다. 설치 경로를 바꾸거나 삭제하기 전에 해제하세요. Filee와 Rayful의 항목은 변경하지 않습니다.
- 현재 가상환경의 pythonw.exe와 고정된 실행 스크립트를 사용합니다. 사내 정책에서 사용자별 메뉴가 허용되어야 합니다. 회사 PC에서는 일반 사용자 권한으로 실행하세요.
- Windows는 선택 파일마다 명령을 실행합니다. 사용자 전용 로컬 파이프로 앱에 전달하고, 마지막 요청 뒤 320ms 동안 추가로 들어오는 경로를 묶습니다. 파일이 많거나 실행이 느리면 선택이 나뉠 수 있으므로 개수를 확인하세요. 원형 툴바에서 작업을 고르기 전에는 변환하거나 등록하지 않습니다.

### ECM 등록

원본은 **원형 툴바 → ECM 등록**, 변환 결과는 **작업 대기열 → 완료된 단일 파일 작업 한 건 선택 → ECM 등록…** 순서로 실행합니다. Rayful ECM의 ‘ECM 컨텐츠 등록’은 일반 PDF의 Shell.Application Verbs 목록에서 확인한 이름입니다. 여러 파일의 일괄 등록은 지원하지 않습니다. 별도 래퍼나 DLL 교체, 서버 주소 지정은 필요하지 않습니다. pywin32로 해당 파일에 Windows가 제공하는 실제 메뉴를 조회합니다. ‘ECM 올리기’, ‘ECM 컨텐츠 등록’, ‘ECM 콘텐츠 등록’ 중 하나만 발견되고 사용자가 파일 경로와 메뉴를 확인한 경우에만 그 메뉴 실행을 요청합니다. 승인된 파일만 선택하고 Rayful 팝업에서 분류와 등록 정보를 확인하세요. **완료**는 로컬 변환 상태입니다. 등록 결과와 문서번호는 ECM에서 별도로 확인해야 합니다.

메뉴가 없거나 여러 개이거나 회사 확장 프로그램이 탐색기 안에서만 노출되면 파일 위치를 엽니다. Windows 11에서는 우클릭 → 더 많은 옵션 표시도 확인하세요. Rayful의 메뉴와 설정은 변경하지 않으며 임의의 localhost 주소로 전송하지 않습니다. 메뉴 방식으로 연동할 수 없다면 담당자에게 공식 호출 규격, 필수 분류·권한 항목과 성공 응답 예시를 요청하세요.

### 디자인 참고

[Filee](https://github.com/KnifeLemon/Filee/tree/9b9653c)의 HomePage.axaml, Soft.axaml 및 DonutGeometry를 참고해 Qt로 구현했습니다. Styles/Icons.axaml에서 가져온 Pictogrammers의 Material Design Icons를 Qt SVG용으로 변환했습니다. [Apache 2.0 고지](docs/Material-Icons-LICENSE.txt)를 참고하세요. [MIT 고지](docs/Filee-LICENSE.txt)를 포함합니다.

## 기본 설치 (승인된 환경에서만)

- Python 3.12+ 및 승인된 오프라인 wheel 준비. 목표는 Windows 11 / Python 3.14이며 실제 Windows 배포는 아직 확인하지 않았습니다.
- 승인된 wheel 디렉터리의 의존성을 설치한 뒤 프로젝트 루트에서 실행합니다. 인터넷에서 패키지나 모델을 자동 다운로드하지 않습니다.
- `python -m su_document_tools.qt_ui` : **추천 Qt 네이티브 앱** (추가 PySide6-Essentials 6.10.2 의존성 필요).
- `python -m su_document_tools.gui` : 기존 Tk 독립 화면.
- Windows 오프라인 설치가 완료된 경우 `launch_windows.cmd` 실행: 프로젝트 전용 .venv의 Qt를 우선 사용하고 Qt가 없으면 오류 표시.
- `python -m su_document_tools.cli --help` : 명령줄.
- `python -m unittest discover -s tests -v` : synthetic 테스트.
- 기존 회사 PC의 SU OCR 폴더와 가상환경을 덮어쓰지 않습니다. 새 전용 환경을 사용합니다.

설치 예시 (회사 승인 offline wheelhouse에 필요한 의존성과 빌드 요구사항 모두 존재하는 경우):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links C:\ApprovedWheelhouse --no-build-isolation .
.\.venv\Scripts\python.exe -m su_document_tools.gui
```

## 0.2 UI 업데이트

- 로그인/웹서버 없는 실제 네이티브 Qt Widgets 데스크톱.
- 홈·변환·문서 OCR·세금계산서 검토·대기열, 라이트/다크, 180ms hover·210ms 화면 전환.
- 드래그 앤 드롭(로컬 파일만), Ctrl+O 선택, Ctrl+K 빠른 작업 팔레트, Tab/Enter 키 조작·ESC 닫기.
- 이미지 품질·가로/세로 최대 크기, PDF 페이지 선택·회전·압축, ZIP, DOCX 텍스트.
- 백그라운드 작업 진행 상태, 완료/실패·대기 중 취소. 실행 중 강제 취소는 지원하지 않음.
- 원문 좌표와 첫 페이지 미리보기, 후보 필드/검산/품목 탭, Excel 내보내기.
- Linux Qt offscreen 실제 앱에서 파일 drop, WEBP 생성 확인, 일반 PDF의 7개 후보값 인식 및 Excel 내보내기까지 검증. Windows 11 실제 화면은 별도 검증 필요. OCR 모델 검증은 아래 참고.

Qt 오프라인 wheelhouse에 PySide6-Essentials 6.10.2, shiboken6 및 필요한 패키지를 준비한 경우 위 설치 명령의 프로젝트 지정 `.[qt]` 사용.
`QT_QPA_PLATFORM=offscreen` (Linux 테스트 전용) 환경변수와 `python -m unittest discover -s tests -v`로 UI 및 코어 테스트 실행. Qt가 없는 환경에서는 UI 테스트만 skip.

## 지금 구현된 기능

| 기능 | 상태 |
|---|---|
| JPG/PNG/WEBP 변환·크기·품질 조정 | 구현; CLI 테스트 |
| 이미지 묶음 PDF, PDF 병합/선택/분리(페이지 범위별 파일), 회전, 스트림 압축 | 구현; 테스트. 압축에 따른 절감량 보장 없음 |
| PDF 페이지별 JPG/PNG/WEBP | 구현; 테스트 |
| ZIP 파일 묶기/압축풀기 | 구현; 테스트. 경로 탈출·중복·심볼릭 링크·암호화·과대 파일 차단 |
| 일반 PDF 텍스트/좌표 추출 | 구현; synthetic 2페이지 테스트 |
| DOCX 문단·표의 텍스트 논리구조 | 구현; synthetic 테이블 테스트. 실제 시각적 페이지/서식 변환 아님 |
| TXT/좌표 JSON, Excel 내보내기 | 구현; synthetic 테스트 |
| 세금계산서 형태 후보 검색, 공급가액/세액/합계 검산, 사업자번호 체크, 품목/저신뢰 검토 | 별도 공급자/구매자 역할, 품목 열, 복수 승인번호 페이지 분리, 충돌 보존; 자동 승인 없음 |
| OCR 검색 PDF | 이미지 및 일반 PDF에 보이지 않는 OCR 텍스트층 추가 구현; synthetic ASCII 추출 확인. 비 ASCII는 승인 Unicode TTF 필요. 합성 한글 PNG와 스캔 PDF 검색 확인, 회전/crop는 추가 검증 필요 |
| 로컬 RapidOCR 어댑터 | 모델 경로 강제, 파일 누락 시 실패. RapidOCR 3.10 / PP-OCRv5 한글·중문 프로필 실제 합성 이미지 검증 |
| Qt 네이티브 UI + Tk fallback, 백그라운드 단일 대기열, 대기 중 취소 | Qt offscreen 실행·렌더·작업 테스트 확인; Windows 실기기 테스트 필요 |
| DOCX/PDF 고품질 왕복, 글로벌 드래그 도넛/트레이, 양식 일반화 | 다음 단계. 아래 상세 설계 참고 |

OCR 옵션 예제: `--model-config local/models.json`. 키 `det`, `cls`, `rec`, `dict`에 서로 호환되는 **사내 승인 로컬 파일**을 직접 지정합니다. `language`와 `det_version`/`cls_version`/`rec_version`은 기존 검증된 모델에 맞게 지정합니다. 기본 classifier는 PP-OCRv4, det/rec는 PP-OCRv5; `language`는 `korean` 또는 `ch`(중국어·영문)처럼 승인된 모델과 일치해야 합니다. 실제 3.14 런타임 및 회사 모델 조합 검증 후 업무에 쓰세요. OCR 이미지 입력 시 모델 파일이 없으면 중단하며 임의 텍스트를 생성하지 않습니다. 로컬 모델 인식 결과는 원문과 대조하고 사용자가 승인해야 합니다.

```text
python -m su_document_tools.cli image sample.png sample.webp --quality 90
python -m su_document_tools.cli image-pdf joined.pdf a.png b.jpg
python -m su_document_tools.cli pdf selected.pdf joined.pdf --pages 1-2 --rotate 90
python -m su_document_tools.cli pdf-images selected.pdf output --format png
python -m su_document_tools.cli extract ordinary.pdf extracted.xlsx --format xlsx
python -m su_document_tools.cli extract ordinary.docx extracted.txt
python -m su_document_tools.cli extract approved.png result.txt --model-config local/models.json
python -m su_document_tools.cli searchable-pdf approved.png result.pdf --model-config local/models.json --font local/approved-font.ttf
python -m su_document_tools.cli zip documents.zip a.png ordinary.pdf
python -m su_document_tools.cli unzip documents.zip extracted-folder
```

출력은 새 파일로만 생성하며 일반 파일에는 임시 파일 후 독점적으로 게시하여 기존 파일을 덮어쓰지 않습니다. 선택한 출력 위치의 파일 시스템이 해당 동작을 지원하지 않는 경우 실패합니다. ZIP은 새 폴더에만 추출, 실패 시 생성된 폴더를 정리합니다.

## 중요 경계

- DRM 우회, 숨은 창/페이지 캡처, 자동 화면 조작, 복호화, 보호정책 변경은 구현하지 않습니다. 암호화 PDF/보호 DOCX/암호 ZIP은 거부합니다. 독점 DRM 표시 형식은 모르는 경우도 있으므로 **파일이 열린다는 사실을 권한 증거로 간주하지 않습니다.** 승인된 일반 입력만 사용자 선택으로 처리해야 합니다.
- OCR 및 파일 변환 수행은 로컬 백그라운드 작업으로 진행할 수 있습니다. 화면 보안 통제를 우회하는 기능은 아니라는 점을 명확히 분리합니다.
- 추출 시 좌표와 인식문자 원본을 보존합니다. 다중 열/세금계산서 라벨 매칭은 heuristic이며 실무 정확도가 보증되지 않습니다.
- Excel 인식값은 문자 그대로 기록하고 수식으로 실행되지 않게 합니다. 회계 금액은 Decimal 검산, 불확실 문자는 자동 고치지 않습니다.
- 원격 업로드/자동 업데이트/외부 API/자동 모델 다운로드는 제품 범위 밖. CLI/UI와 OCR 시작 시 Python-level DNS/socket 차단을 적용합니다. 네이티브 확장까지 전부 차단하는 OS 방화벽은 아니므로 승인 패키지 및 조직 네트워크 정책을 별도로 검증합니다.

[개발 및 수용 기준](docs/ARCHITECTURE.md) · [테스트 결과](docs/VALIDATION.md)

## 회계 OCR 검증 업데이트

- [실제 로컬 OCR 합성 문서 검증·모델 프로필](docs/OCR_VALIDATION.md) 참고.
- Excel에 `후보비교` 탭을 추가해 포맷·신뢰도·좌표를 함께 기록합니다. 복수 승인번호가 감지되면 페이지별로 명시적 번호가 일치하는 것만 그룹화하며, 승인번호가 없거나 복수 후보인 페이지는 별도 검토 대상으로 남깁니다.
- 합성 입력에서 한국어 ROI 31개 중 28개(공백 무시), 중국어/영문 5개 중 5개가 정확했습니다. 한국어 9개 필드 후보·2개 품목 행을 추출하고 불확실 헤더와 검증번호 불일치를 표시했습니다. 이는 소규모 합성 테스트이며 회사 실데이터 정확도 보장 아님.
