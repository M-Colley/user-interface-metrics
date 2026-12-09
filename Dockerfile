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
FROM python:3.13-slim-trixie
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

# Optional dependency groups; add ",ml" for NIMA, UMSI, and MD-EAM (about 1 GB more)
ARG UIM_EXTRAS=server,text

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    UV_TORCH_BACKEND=cpu \
    UIM_HOST=0.0.0.0 \
    UIM_PORT=8888 \
    UIM_FRONTEND_DIR=/opt/uim/frontend \
    UIM_WEIGHTS_DIR=/data/weights

WORKDIR /opt/uim
COPY pyproject.toml README.md LICENSE THIRD_PARTY_NOTICES.md ./
COPY src ./src
RUN uv pip install --system --no-cache ".[${UIM_EXTRAS}]" \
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
