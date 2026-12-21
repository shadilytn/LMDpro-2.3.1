# LMDpro 2.3.2 — Full-Stack Autonomous AI eLearning Platform

Full-stack TypeScript / React 19 / Express platform integrated with the open-source **`lmdpro-mcp`** ecosystem (`lmdpro-mcp/`, `lmdpro-api/`, `lmdpro-cli/`, `lmdpro-sdk/`), live **61-course / 60-blog** Odoo 19 LMS (`https://lmdpro.app`), **free multi-provider agentic AI routing**, **scoped SHA-256 Developer API Keys**, **NotebookLM Studio**, **Video Explainer Engine**, and **hardened isolated Sandbox & Docker Compose deployment**.

## Repository Layout

- **`lmdpro-mcp/`** — JSON-RPC 2.0 MCP Server (**26 tools**), `server.json`, `mcp.connectors.json`
- **`lmdpro-api/`** — FastAPI OpenAPI 3.1 API, `lmdpro_engine/`, `sandbox_server/`, `Dockerfile`, `Dockerfile.sandbox`, `docker-compose.yml`, `nginx/`, `deploy/`
- **`lmdpro-cli/`** — `lmdpro` CLI (`doctor`, `db-stats`, `research-lms`, `notebooklm`, `video-render`, `sandbox-run`, `export-blog`, `serve-mcp`, `serve-api`)
- **`lmdpro-sdk/`** — Python `LMDproClient` (`client.py`) & zero-dependency TypeScript `@lmdpro/sdk` (`index.ts`, `package.json`)
- **`skills/`** — 5 `skills.sh`-compatible `SKILL.md` skills (`npx skills add shadilytn/lmdpro-mcp`)
- **`data/lmdpro.db` & `data/db_schema.sql`** — Live open-source SQLite database (**61** courses, **60** blog posts, **20** LMS presets, **3** synthesized Learning Paths, **5** skills, **1** NotebookLM pack, **6** capability entries)
- **`src/services/backend/freeAgenticRouter.ts`** — Automatic fallback across OpenRouter `:free`, Groq, Gemini AI Studio, Cloudflare Workers AI, and Ollama
- **`src/services/backend/apiKeyManager.ts`** — Hardened `lmd_live_` SHA-256 scoped developer tokens with expiry, revocation & per-key rate limiting
- **`src/data/openLmsEcosystem.ts`** — Structured metadata for 20 open-source & enterprise LMS platforms

## Express Backend Endpoints Added (`server.ts`)

- `GET /api/health` — reports `hasAnyFreeProvider` & live `providers[]`
- `GET /api/agentic/providers`, `POST /api/agentic/generate`, `POST /api/agentic/automate-course`
- `GET /api/skills`, `GET /api/standards/frameworks`, `GET /api/lms/presets`
- `GET /api/dev/keys`, `POST /api/dev/keys`, `POST /api/dev/keys/verify`, `DELETE /api/dev/keys/:id`
- `POST /api/notebooklm/studio`, `POST /api/video/storyboard`
- `GET /api/sandbox/status`, `POST /api/sandbox/execute`

## Quickstart

```bash
npm install
cp .env.example .env
npm run dev
```

For the isolated Python API + Sandbox + PostgreSQL + Nginx stack:

```bash
cd lmdpro-api && docker compose up -d --build
```

- Live site: https://lmdpro.app · Courses: https://lmdpro.app/slides · Magazine: https://lmdpro.app/catalogue · Blog: https://lmdpro.app/blog · Developer Docs: https://lmdpro.app/docs
- Companion repo: https://github.com/shadilytn/lmdpro-mcp
