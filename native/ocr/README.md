# Local Korean recognition assets

These are public assets for development. No internal documents or internal weights are included. The app reads model.json relative to this folder. It does not fetch model files during recognition.

- RapidAI [RapidOCR 3.10.0 ONNX catalog](https://www.modelscope.cn/models/RapidAI/RapidOCR/files?Revision=v3.10.0) and [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), Apache-2.0. det.onnx and rec.onnx are PP-OCRv5 mobile ch_PP-OCRv5_det_mobile and korean_PP-OCRv5_rec_mobile. keys.txt copies the recognition model's character metadata. cls.onnx is ch_ppocr_mobile_v2.0_cls_mobile from the rapidocr 3.10.1 wheel. See RapidOCR-LICENSE.
- [Nanum Gothic Regular](https://github.com/google/fonts/tree/main/ofl/nanumgothic) by NHN Corporation, SIL OFL 1.1, unmodified. See OFL.txt.

Run sha256sum -c SHA256SUMS in this directory to check the assets. Inspect representative documents before relying on recognized amounts. OCR can add or omit digits even in clear scans.
