# Reproducible production-oriented GGE API image.
# Multi-platform OCI index digest for the official Python 3.12 slim Bookworm image.
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/srv/gge/.venv \
    PATH="/srv/gge/.venv/bin:$PATH" \
    GGE_ENVIRONMENT=production \
    GGE_UPLOAD_DIR=/srv/gge/var/quarantine \
    GGE_RESEARCH_UPLOAD_DIR=/srv/gge/var/research/quarantine

WORKDIR /srv/gge

RUN groupadd --system --gid 10001 gge \
    && useradd --system --uid 10001 --gid gge --home-dir /srv/gge --no-create-home gge

# Install only locked runtime dependencies first for stable layer caching.
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY country_profiles ./country_profiles
COPY frontend ./frontend

RUN uv sync --frozen --no-dev \
    && mkdir -p /srv/gge/var/quarantine /srv/gge/var/research/quarantine \
    && chown -R 10001:10001 /srv/gge

USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).read()"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1"]
