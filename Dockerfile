# Reproducible production-oriented GGE API image.
# Official Python 3.12 slim Trixie multi-platform OCI index digest.
ARG SOURCE_DATE_EPOCH=0
FROM python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ARG DEBIAN_SNAPSHOT=20261220T000000Z
RUN set -eux; \
    rm -f /etc/apt/sources.list /etc/apt/sources.list.d/*.sources /etc/apt/sources.list.d/*.list; \
    printf '%s\\n' \
      'Types: deb' \
      "URIs: https://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}/" \
      'Suites: trixie trixie-updates' \
      'Components: main' \
      'Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg' \
      'Check-Valid-Until: no' \
      '' \
      'Types: deb' \
      "URIs: https://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT}/" \
      'Suites: trixie-security' \
      'Components: main' \
      'Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg' \
      'Check-Valid-Until: no' \
      > /etc/apt/sources.list.d/gge-snapshot.sources; \
    DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::Check-Valid-Until=false update; \
    DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
      -o Dpkg::Options::=--force-confdef \
      -o Dpkg::Options::=--force-confold; \
    apt-get clean; \
    rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/* /var/log/apt/* /var/log/dpkg.log

# Official uv 0.13.15 Debian slim multi-platform image pinned by digest.
COPY --from=ghcr.io/astral-sh/uv:0.13.15-debian-slim@sha256:2f16e3053e49ebb0289451eee8f645979427a6dadeb4e3e50e37257026513363 /usr/local/bin/uv /usr/local/bin/

ARG SOURCE_DATE_EPOCH=0
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/srv/gge \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH} \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/srv/gge/.venv \
    PATH="/srv/gge/.venv/bin:$PATH" \
    GGE_ENVIRONMENT=production \
    GGE_UPLOAD_DIR=/srv/gge/var/quarantine \
    GGE_RESEARCH_UPLOAD_DIR=/srv/gge/var/research/quarantine

WORKDIR /srv/gge

# Apply currently published Debian security and stable updates from the pinned
# Trixie base before installing the application runtime. The repeated clean
# builds in CI verify that this update step is reproducible within one run.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 10001 gge \
    && useradd --system --uid 10001 --gid gge --home-dir /srv/gge --no-create-home gge

COPY pyproject.toml uv.lock README.md LICENSE ./
RUN UV_CACHE_DIR=/tmp/uv-cache uv sync --frozen --no-dev --no-install-project \
    && rm -rf /tmp/uv-cache /root/.cache/uv

COPY app ./app
COPY country_profiles ./country_profiles
COPY frontend ./frontend

RUN mkdir -p /srv/gge/var/quarantine /srv/gge/var/research/quarantine \
    && chown -R 10001:10001 /srv/gge

USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).read()"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1"]
