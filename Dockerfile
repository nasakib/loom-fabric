# Loom Fabric gateway image.
# Builds the installed package (not an editable install), runs as a non-root user,
# and keeps all writable state under LOOM_HOME=/data.
FROM python:3.12-slim-bookworm AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    LOOM_HOME=/data \
    PORT=8000

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    pciutils \
    procps \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md LICENSE ./
COPY loom ./loom
COPY fabric ./fabric

RUN pip install --upgrade pip && pip install .

RUN useradd --create-home --uid 10001 loom \
    && mkdir -p /data \
    && chown -R loom:loom /data /app

USER loom

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health || exit 1

CMD ["uvicorn", "loom.gateway.app:app", "--host", "0.0.0.0", "--port", "8000"]
