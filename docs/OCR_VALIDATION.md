# 로컬 OCR 및 회계 추출 검증 (2026-12-28)

## 검증 범위
- Linux/Python 3.12, RapidOCR 3.10.0, ONNX Runtime 1.32.0 CPU(2 intra-op threads, 1 inter-op thread), Pillow 13.0.0. 공개 모델만 별도 클라우드 작업 폴더에 내려받아 검사했으며 모델 바이너리·회사 문서·실제 회사 OCR 결과는 저장소에 넣지 않음.
- 기존 코드가 문자열로 전달하던 설정을 RapidOCR enum 값으로 수정. 모델 버전·종류·언어 프로필 명시. 기본 인식 score cutoff 0.2(그 이하 원문이 자동 복구되는 것은 아님); 신뢰도 <0.85 후보 검토 대상. Python DNS/socket audit guard 적용. 네이티브 라이브러리까지 통제하는 OS 차원의 네트워크 격리는 별도.
- 합성 한국어 세금계산서 1장(1420×1050, 의도적인 검증번호 오류), 중국어/영문 보고서 1장(1100×440). 각 글상자 매칭 후 공백 제거로 완전 일치 집계. 정확도 표본이 매우 작아 일반화 금지.

| 시험 | 결과 |
| --- | --- |
| 한국어 OCR 영역 정확 일치 | 28/31 (90.3%), 영역 검출 31/31, 2.67초 |
| 한글 주문/세금계산서 구조 | 승인번호/작성일/양쪽 등록번호·상호/공급가액/세액/합계 9개 값 일치, 2개 품목 |
| 금액 검산 | 2,969,000 + 296,900 = 3,265,900, 품목 합계와 일치 |
| 불확실 검토 | 품목·수량·세액 헤더 오인식(눔묘·을·Ho) → 좌표 기준 후보와 경고, 의도적 구매자 검증번호 불일치 경고 |
| 중국어+영문 OCR | 5/5, 1.28초 (1,234,567.89, (1,000.50), Ni 22.32% 포함) |
| Python 네트워크 guard | OCR 후 localhost DNS 호출 차단 확인 |
| 자동 회귀 | 기존 16 + Qt 6 + 회계 6 = 28/28 |

소규모 합성 청사진의 결과이며 제품의 약정 OCR 정확도, 회계 검수 승인 또는 Windows 설치 검증을 의미하지 않음. 한글과 중국어/영문을 별도 모델로 실행했으며 한 장에 복합 언어가 섞인 실제 보고서의 일반적 모델 자동 선택은 미구현.

## 모델 프로필 (설치 준비 단계에서만)

아래 파일은 [RapidOCR 3.10.0](https://github.com/RapidAI/RapidOCR)의 `default_models.yaml`에 등록된 ModelScope 공식 아티팩트. 실제 모델 파일은 보안 승인 배포 방식으로 설치하고 SHA-256을 검증. 모델 및 설치용 wheel을 Git에 커밋하지 않는다.

| 파일 | SHA-256 |
| --- | --- |
| `ch_PP-OCRv5_det_mobile.onnx` | `4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae` |
| `ch_ppocr_mobile_v2.0_cls_mobile.onnx` (PP-OCRv4) | `e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c` |
| `korean_PP-OCRv5_rec_mobile.onnx` | `cd6e2ea50f6943ca7271eb8c56a877a5a90720b7047fe9c41a2e541a25773c9b` |
| `ch_PP-OCRv5_rec_mobile.onnx` | `5825fc7ebf84ae7a412be049820b4d86d77620f204a041697b0494669b1742c5` |

[공개 모델 원본](https://www.modelscope.cn/models/RapidAI/RapidOCR/tree/v3.10.0/onnx). 검증 당시 승인된 로컬 ONNX의 `character` metadata와 같은 사전 텍스트를 별도로 지정(네트워크 다운로드 없음). 실제 V1 모델은 파일명/버전이 다를 수 있으므로 사용 환경에서 검증 필요.

`local/korean.json` (경로는 JSON 파일 기준 상대 경로):

```json
{
  "det": "ch_PP-OCRv5_det_mobile.onnx",
  "cls": "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
  "rec": "korean_PP-OCRv5_rec_mobile.onnx",
  "dict": "korean.txt",
  "language": "korean",
  "det_version": "PP-OCRv5",
  "cls_version": "PP-OCRv4",
  "rec_version": "PP-OCRv5",
  "rec_type": "mobile"
}
```

중국어/영문 프로필은 `rec`를 `ch_PP-OCRv5_rec_mobile.onnx`, 그에 맞는 사전과 `language: ch`로 변경. 모델·사전 경로를 모두 명시하지 않으면 앱은 처리하지 않음. 사용자 지정 모델 및 사전 조합 자체의 호환성은 배포 검증 범위.

재현 명령(승인된 로컬 모델 JSON과 CJK 글꼴 사용):

```sh
python scripts/ocr_synthetic_benchmark.py --korean-config local/korean.json --chinese-config local/chinese.json --font /approved/NotoSansCJK-Regular.ttc --korean-font-index 1 --chinese-font-index 2
python -m unittest discover -s tests -v
```

`--workbook` 옵션으로 합성 검토 XLSX를 새 경로에 저장 가능. 이 스크립트는 OCR 런타임에 모델을 자동 다운로드하지 않는다.

## 회계 처리 향상 및 잔여 위험

- 좌우 공급자/공급받는자 영역의 반복 등록번호·상호를 역할 헤더와 좌표로 구분. 애매할 때는 문서 검토.
- 인식 헤더 5개 중 일부가 잘못 인식되더라도 단가/공급가액 앵커와 5열 위치가 일치하고 금액 형식이 유효한 품목 행만 후보 추출, 제목 uncertainty를 반드시 상기. 계산은 Decimal; 괄호 음수와 수학 기호 유니코드 minus 지원, 1O0/잘못된 쉼표 등은 자동 수정 금지. 품목 수량×단가, 공급가액/세액 합계, 총합과 사업자번호 체크.
- 복수 승인번호가 보이면 각 명시 번호를 가진 페이지끼리만 그룹화. 번호 없는 페이지는 별도 검토, 번호가 여럿인 단일 페이지는 master 값을 비우고 원문 후보/좌표 유지. Excel 문서별 master·품목·확인필요 및 후보비교 기록.
- 아직 표/레이아웃의 일반 모델은 없음(휴리스틱뿐). [RapidTable](https://github.com/RapidAI/RapidTable), [TableStructureRec](https://github.com/RapidAI/TableStructureRec) 기반 로컬 표 구조 모듈을 optional로 평가하고, 더 복잡한 서식/다단 문서에는 [PP-StructureV3](https://paddlepaddle.github.io/PaddleX/latest/en/pipeline_usage/tutorials/ocr_pipelines/PP-StructureV3.html) 후보를 별도 검토. 모델 다운로드·라이선스·실행 환경·실제 정확도 및 메모리 측정을 확인 후 도입. 자동 회계 전기·DRM/보호 화면 비인가 캡처는 범위 밖.
