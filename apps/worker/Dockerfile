# Worker image with the `ocr` extra (PaddleOCR, VietOCR, OpenCV, CPU-only torch).
# Build from the REPO ROOT (needs ml/, data/terminology, packages/anatomy-assets):
#   docker build -f apps/worker/Dockerfile -t medilens-worker .
# /app mirrors the repo layout so the code's repo-root lookups work; the package is an editable
# install so its __file__ sits under /app/apps/worker/src (not site-packages).
# Build stage: tooling (uv, pip, setuptools, wheel) stays here and is not shipped.
FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d AS build
WORKDIR /app/apps/worker
RUN pip install --no-cache-dir --upgrade pip setuptools wheel uv
COPY apps/worker/pyproject.toml apps/worker/README.md ./
COPY apps/worker/src ./src
COPY ml/prompts /app/ml/prompts
COPY ml/schemas /app/ml/schemas
COPY packages/anatomy-assets/units /app/packages/anatomy-assets/units
COPY data/terminology /app/data/terminology
# CPU wheels for torch (no CUDA, saves ~2 GB); other packages still resolve from PyPI.
RUN uv venv /opt/venv && uv pip install --python /opt/venv/bin/python --no-cache \
    --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match \
    -e ".[ocr]"

# Fetch OCR weights at build time (no runtime download, which blew OCR_TIMEOUT_S on first use).
# HOME -> ~/.paddleocr. /opt/models stays root-owned and read-only (a+rX) for the runtime user.
# VietOCR gets a local weights path (hash-checked) so Predictor never downloads or caches at runtime.
# vocr.vn serves an expired TLS cert: weights come from the same pinned HF mirror + SHA-256 as CI (#471),
# and the merged VietOCR config is the reviewed copy in the repo.
COPY apps/worker/scripts/fetch_vietocr_weights.py apps/worker/scripts/vietocr_vgg_transformer.yml /tmp/ocr/
ENV HOME=/opt/models VIETOCR_CONFIG=/opt/models/vgg_transformer.yml VIETOCR_WEIGHTS=/opt/models/vgg_transformer.pth
# libgomp1 (OpenMP) + libgl1/libglib2.0-0 (opencv-python, pulled by paddleocr): needed to import the engines.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /opt/models \
    && /opt/venv/bin/python /tmp/ocr/fetch_vietocr_weights.py "$VIETOCR_WEIGHTS" \
    && cp /tmp/ocr/vietocr_vgg_transformer.yml "$VIETOCR_CONFIG" \
    && echo "380512193a8b6cbf6fad80deacdc9b6939d10d473d199892fc6408d13775ea59  /opt/models/vgg_transformer.pth" | sha256sum -c - \
    && /opt/venv/bin/python -c "from medilens_worker.ocr.adapters import PaddleVietOcrEngine as E; E().load()" \
    && cd /opt/models/.paddleocr/whl \
    && printf '%s\n' \
       "83676ec730627ab4502f401410a4b6a3ce1c0bb98fa249b71db055b6bddae051  det/en/en_PP-OCRv3_det_infer/inference.pdiparams" \
       "c4bfb1b05d9d1d5a760801eaf6d20180ef7e47bcc675fb17d1f3a89da5fef427  det/en/en_PP-OCRv3_det_infer/inference.pdmodel" \
       "fa6f22a8b2a669c7d5b4dfd2607491abd4cd2467adf7077c9cc70ce8c47b61d9  rec/latin/latin_PP-OCRv3_rec_infer/inference.pdiparams" \
       "23e11a537d8cd7ebab669a9e48fb12f49c295ca9ecde398c6b5460830bd174b8  rec/latin/latin_PP-OCRv3_rec_infer/inference.pdmodel" \
       "d1efda1b80e174b4fcb168a035ac96c1af4938892bd86a55f300a6027105d08c  cls/ch_ppocr_mobile_v2.0_cls_infer/inference.pdiparams" \
       "3c4337ec61722a20b1dca2e5bfaffc313c0592bc89ad6e0d45168224186f6683  cls/ch_ppocr_mobile_v2.0_cls_infer/inference.pdmodel" \
       | sha256sum -c - \
    && chmod -R a+rX /opt/models

# Runtime stage: only the venv; pip/setuptools/wheel removed from the base image.
FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d
# libgomp1/libgl1/libglib2.0-0: OpenMP + opencv shared libs needed by paddle/torch/cv2.
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends libgomp1 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && (pip uninstall -y setuptools wheel pip 2>/dev/null || true)
COPY --from=build /opt/venv /opt/venv
COPY --from=build /app /app
COPY --from=build /opt/models /opt/models
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 HOME=/opt/models VIETOCR_CONFIG=/opt/models/vgg_transformer.yml VIETOCR_WEIGHTS=/opt/models/vgg_transformer.pth
WORKDIR /app
USER 10001
CMD ["python", "-m", "medilens_worker.main"]
