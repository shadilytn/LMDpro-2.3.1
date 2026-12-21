FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# System deps for Video Explainer MP4 rendering & crisp fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-liberation \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Non-root user
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin lmdpro

WORKDIR /app
COPY pyproject.toml README.md server.json mcp.connectors.json ./
COPY lmdpro_engine ./lmdpro_engine
COPY mcp_server ./mcp_server
COPY api ./api
COPY sdk ./sdk
COPY cli ./cli
COPY skills ./skills
COPY data ./data
COPY scripts ./scripts

RUN pip install --no-cache-dir ".[postgres]" && \
    mkdir -p /app/exports && \
    chown -R lmdpro:lmdpro /app

USER lmdpro
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8080/health || exit 1

CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8080"]
