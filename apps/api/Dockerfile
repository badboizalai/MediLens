# Build stage: tooling (uv, pip, setuptools, wheel) stays here and is not shipped.
FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d AS build
WORKDIR /app
RUN pip install --no-cache-dir --upgrade pip setuptools wheel uv
COPY apps/api/pyproject.toml ./
COPY apps/api/src ./src
RUN uv venv /opt/venv && uv pip install --python /opt/venv/bin/python --no-cache .

# Runtime stage: only the venv; pip/setuptools/wheel removed from the base image.
FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d
# Pull Debian security fixes newer than the base image (Trivy HIGH/CRITICAL gate).
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
RUN pip uninstall -y setuptools wheel pip 2>/dev/null || true
COPY --from=build /opt/venv /opt/venv
COPY data/terminology /app/data/terminology
ENV PATH="/opt/venv/bin:$PATH" MEDILENS_TERMINOLOGY_DIR=/app/data/terminology
WORKDIR /app
USER 10001
CMD ["uvicorn", "medilens.main:app", "--host", "0.0.0.0", "--port", "8000"]
