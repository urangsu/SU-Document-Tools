# SU Document Tools 1.0 RC

[Windows 사용 안내](SU-1.0-RC.md) · [검증 범위](docs/SU-RC-검증.md)

[개발 환경 및 확인 순서](native/START-KO.md) · [데스크톱 소스](native/desktop) · [내장 한국어 OCR](native/ocr)

[KnifeLemon/Filee 2.8.0](https://github.com/KnifeLemon/Filee/tree/9b9653ccd1a894c733f452b8b487d6acc26b9ea5)의 데스크톱 소스를 이 저장소에서 직접 관리합니다. 원본의 [MIT 라이선스](native/desktop/LICENSE)와 [외부 구성요소 고지](native/desktop/THIRD-PARTY-NOTICES.md)를 유지했습니다. Windows UI Automation은 [Interop.UIAutomationClient](native/UIAutomation-LICENSE.txt)를 사용합니다. 원본 Filee 설치 없이 개발할 수 있습니다. 별도 설치 패키지는 아직 만들지 않습니다.

- 탐색기에서 파일 위에 Alt+우클릭 또는 Ctrl+좌클릭하면 C#과 Avalonia로 만든 Filee 원형 메뉴가 열립니다. 기본 변환을 앞에 두고 PDF에 OCR, PDF 작업 그룹과 ECM 등록을 추가했습니다. 왼쪽 ‘도넛 편집’에서 파일 형식별 작업을 추가하거나 빼고 순서를 변경합니다.
- PDF 그룹에서 Filee의 병합, PNG 변환, 분할, 페이지 순서 변경·삭제, 좌우 회전을 사용합니다. OCR 그룹에는 즉석 OCR, 미리보기, TXT, Excel, 검색 PDF, 세금계산서 검토가 있습니다. Excel 출력은 셀 양 끝의 공백을 제거하고 단어 사이 공백과 빈 열의 위치는 보존합니다.
- 별도 SU 문서 도구의 OCR·PDF 처리 창은 Python과 Qt를 사용합니다. 같은 사용자와 작업본의 요청은 한 창에서 순차 처리합니다. 미리보기는 작업 이력에 추가하지 않습니다. 90초 동안 작업이 없으면 OCR 세션 캐시를 비웁니다.
- 일반 변환과 문서 OCR은 기본적으로 원본 폴더에 이름_변환, 이름_OCR로 저장합니다. 저장 위치는 일반 설정에서 변경합니다. 완료 후 결과 폴더에서 필요한 파일만 확인합니다. OCR 작업 기록은 실행 중에만 유지됩니다. 세금계산서 검토 결과는 창에서 Excel로 직접 저장합니다.
- 원본 SU OCR V1과 내부 데이터는 별개로 관리합니다. 한국어 인식 모델과 글꼴은 공개 자료입니다. 회사 승인과 사내 환경 검증은 별도입니다. 아래 Python 기능과 로컬 통신 제한은 데스크톱 전체에 적용되지 않습니다.

### 탐색기 우클릭 메뉴

SU 문서 도구의 일반 설정에서 추가 옵션 등록을 켜면 현재 사용자에게 SU 문서 변환 메뉴를 추가합니다. 개발 앱의 SU-Docs.exe에 선택 파일 경로를 전달합니다. 기존 Rayful 메뉴는 유지합니다.

### ECM 등록

원본은 **원형 툴바 → ECM 등록**, 변환 결과는 **작업 대기열 → 완료된 단일 파일 작업 한 건 선택 → ECM 등록…** 순서로 실행합니다. Rayful ECM의 ‘ECM 컨텐츠 등록’은 일반 PDF의 Shell.Application Verbs 목록에서 확인한 이름입니다. 여러 파일의 일괄 등록은 지원하지 않습니다. 별도 래퍼나 DLL 교체, 서버 주소 지정은 필요하지 않습니다. pywin32로 해당 파일에 Windows가 제공하는 실제 메뉴를 조회합니다. ‘ECM 올리기’, ‘ECM 컨텐츠 등록’, ‘ECM 콘텐츠 등록’ 중 하나만 발견되고 사용자가 파일 경로와 메뉴를 확인한 경우에만 그 메뉴 실행을 요청합니다. 승인된 파일만 선택하고 Rayful 팝업에서 분류와 등록 정보를 확인하세요. **완료**는 로컬 변환 상태입니다. 등록 결과와 문서번호는 ECM에서 별도로 확인해야 합니다.

메뉴가 없거나 여러 개이거나 회사 확장 프로그램이 탐색기 안에서만 노출되면 파일 위치를 엽니다. Windows 11에서는 우클릭 → 더 많은 옵션 표시도 확인하세요. Rayful의 메뉴와 설정은 변경하지 않으며 임의의 localhost 주소로 전송하지 않습니다. 메뉴 방식으로 연동할 수 없다면 담당자에게 공식 호출 규격, 필수 분류·권한 항목과 성공 응답 예시를 요청하세요.

## Python 처리기 개발

독립 Qt 화면은 개발용으로 `python -m su_document_tools.qt_ui`에서 확인합니다. Windows 기본 실행은 `launch_windows.cmd`입니다. 단위 테스트는 `python -m unittest discover -s tests -v`로 실행합니다. **개발 환경**에서 테스트에 사용하는 Python 패키지를 먼저 설치하세요.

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
