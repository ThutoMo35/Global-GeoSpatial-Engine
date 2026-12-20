# Production-oriented GGE API image.
# The base tag is intentionally explicit; pin its OCI digest together with the
# dependency lock before publishing a release image.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    GGE_ENVIRONMENT=production \
    GGE_UPLOAD_DIR=/srv/gge/var/quarantine \
    GGE_RESEARCH_UPLOAD_DIR=/srv/gge/var/research/quarantine

WORKDIR /srv/gge

RUN groupadd --system --gid 10001 gge \
    && useradd --system --uid 10001 --gid gge --home-dir /srv/gge --no-create-home gge

COPY pyproject.toml README.md LICENSE ./
COPY app ./app
COPY country_profiles ./country_profiles
COPY frontend ./frontend

RUN python -m pip install --no-cache-dir --no-compile . \
    && mkdir -p /srv/gge/var/quarantine /srv/gge/var/research/quarantine \
    && chown -R 10001:10001 /srv/gge

USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).read()"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1"]
