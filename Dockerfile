# syntax=docker/dockerfile:1
# UIM web application: docker compose up --build, then open http://localhost:8888

# Frontend build
FROM node:24-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Application
# Python 3.14: pyclipper, a dependency of rapidocr, has no Python 3.15 wheels yet
# (fonttools/pyclipper#68), and the slim image has no compiler to build it.
FROM python:3.14-slim-trixie
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv

# Optional dependency groups; add ",ml" for NIMA, UMSI, and MD-EAM (about 1 GB more)
ARG UIM_EXTRAS=server,segmentation,text

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/uim/.venv \
    PATH=/opt/uim/.venv/bin:$PATH \
    UIM_HOST=0.0.0.0 \
    UIM_PORT=8888 \
    UIM_FRONTEND_DIR=/opt/uim/frontend \
    UIM_WEIGHTS_DIR=/data/weights

WORKDIR /opt/uim
COPY pyproject.toml uv.lock README.md LICENSE THIRD_PARTY_NOTICES.md ./
COPY src ./src
# Install the locked dependency versions (uv.lock) with the selected extras.
# The Node.js runtime of Playwright needs libatomic1, which the slim image does not include.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends libatomic1 \
    && uv sync --locked --no-dev --no-editable \
        $(for extra in $(echo "${UIM_EXTRAS}" | tr ',' ' '); do printf -- "--extra %s " "$extra"; done) \
    && playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*
COPY --from=frontend /frontend/dist ./frontend

RUN useradd --create-home --uid 1000 uim && mkdir -p /data && chown uim /data
USER uim
VOLUME /data
EXPOSE 8888
HEALTHCHECK --interval=30s --timeout=5s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8888/api/health', timeout=4)"
CMD ["uim", "serve"]
