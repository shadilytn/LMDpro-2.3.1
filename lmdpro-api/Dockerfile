FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY lmdpro_engine ./lmdpro_engine
COPY mcp_server ./mcp_server
COPY api ./api
COPY sdk ./sdk
COPY cli ./cli
COPY skills ./skills
RUN pip install --no-cache-dir .
EXPOSE 8080
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8080"]
