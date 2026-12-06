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
# HOME -> ~/.paddleocr; TMPDIR -> VietOCR's download cache (it caches in tempfile.gettempdir()).
ENV HOME=/opt/models TMPDIR=/opt/models/tmp VIETOCR_CONFIG=/opt/models/vgg_transformer.yml
# libgomp1 (OpenMP) + libgl1/libglib2.0-0 (opencv-python, pulled by paddleocr): needed to import the engines.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p $TMPDIR \
    && /opt/venv/bin/python -c "from vietocr.tool.config import Cfg; Cfg.load_config_from_name('vgg_transformer').save('$VIETOCR_CONFIG')" \
    && /opt/venv/bin/python -c "from medilens_worker.ocr.adapters import PaddleVietOcrEngine as E; E().load()" \
    && chmod -R a+rX /opt/models && chown 10001 $TMPDIR  # tempfile only honours TMPDIR if the runtime user can write it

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
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 HOME=/opt/models TMPDIR=/opt/models/tmp VIETOCR_CONFIG=/opt/models/vgg_transformer.yml
WORKDIR /app
USER 10001
CMD ["python", "-m", "medilens_worker.main"]
