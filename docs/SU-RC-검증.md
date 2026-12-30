# SU Docs 1.0 RC 개발 기록

## 실행과 복원
- 개발 빌드는 native/build.ps1을 사용합니다. 개발 실행은 launch_windows.cmd로 합니다. 결과는 build/SU-Docs-RC입니다. 개발 환경에서는 .tools/dotnet, .venv, native/ocr가 필요합니다.
- 독립 검증판은 build/SU-Docs-1.0-RC/Start-SU-Docs.cmd로 시작합니다. 두 실행본은 서로 다른 설정 폴더를 사용합니다. 동시 실행하면 전역 단축키가 겹칩니다. 테스트 중 설정은 .tools/qa-profile에 분리했습니다.
- 새 패키지는 빈 스테이징 폴더에서 scripts/stage_office.py prepare, native/build.ps1, scripts/stage_office.py finish, scripts/zip_office.py 순으로 만듭니다. 기존 빌드를 보존하기 위해 prepare와 zip은 기존 경로를 덮어쓰지 않습니다. 기존 .venv와 Python 3.12, 원래 개발 폴더의 Pandoc·Upscayl, .tools/verified의 검증된 rhwp.zip, RealESRGAN 모델 쌍과 압축 해제된 7-Zip이 필요합니다. 다른 환경에서는 이 준비물을 재검증합니다.

## 최신 변경 검증
- Python 테스트 58건과 도넛 입력 및 편집기 실행 검사를 통과했습니다. 단축키는 앱 내부 모의 입력으로 검사했습니다.

## 초기 RC 테스트 근거
- .tools/final-rc.log에 Python 56건, .tools/rc-build.log에 C# 제스처와 설정 저장, 사무용 프로필, 출력 이름에 관한 테스트가 기록돼 있습니다. 빌드 경고 16개, 오류 0개입니다.
- native/office-check는 합성 PDF 경로를 받아 PDF → PPTX → HWPX → PDF와 Markdown → PPTX 경로를 확인합니다. 테스트 실행 파일 옆 engines에 rhwp와 pandoc이 필요합니다. .tools/roundtrip.log에 결과 경로가 있습니다. 1쪽의 ‘SU Docs Test 12345’ 문구를 다시 읽었습니다.
- 내장 Python의 Qt 창에서 모의 화면 입력 ‘견적서 Quotation 12345’와 캡처 취소 복귀를 확인했습니다. 빈 이미지에 대한 안내와 오래된 결과 무시, 클립보드 이미지의 인식문 복사도 확인했습니다.
- Windows에서 새 실행본의 홈, OCR, 원형 툴바, SU Document Tools 즉석 OCR 화면을 열어 확인했습니다. 백그라운드로 시작한 테스트 실행본은 정상 종료했습니다.

## 정식 배포 전
- 실제 사용자가 다중 모니터 배율, 드래그 영역, 탐색기 파일 선택, 다중 문서, 보호된 폴더의 원본 보존, ECM 메뉴 확인을 업무 환경에서 검증합니다. 실문서나 ECM 실제 등록으로 시험하지 않았습니다.
- 구형 PPT·DOC용 LibreOffice 및 동영상 엔진은 패키지에 넣지 않았습니다. GPU가 Vulkan을 지원하는 PC에서 이미지 화질 개선을 확인합니다. Office 파일의 레이아웃 재현과 대규모 병합 성능은 추가 검증이 필요합니다.
- 외부 업데이트, 엔진과 모델 내려받기, 갤러리, 브라우저 링크 내려받기를 제한했습니다. 외부 통신 전면 차단을 확인한 것은 아닙니다. 패키지를 배포하기 전 조직 정책, 서명, 라이선스 및 소스 제공 조건, 네트워크 접근을 검토합니다.
