# LMDpro 2.3.1 — Autonomous AI Agentic eLearning Platform

Full-stack TypeScript/React 19/Express platform powering LMDpro's adaptive learning dashboard, interactive labs, Socratic AI tutoring, **free multi-provider agentic AI backend routing**, **MCP HTTP/SSE server**, and **`skills.sh`-compatible agent skills**.

## What's New in 2.4 Integration

- **Free Agentic AI Multi-Provider Router** (`src/services/backend/freeAgenticRouter.ts`): Automatic fallback across **Groq**, **Google Gemini AI Studio**, **OpenRouter `:free`**, **Cloudflare Workers AI**, and local **Ollama**.
- **Academic Benchmarks & Tier Engine** (`src/services/backend/elearningStandards.ts`): Levels 1–5 XP/badges/mastery thresholds aligned with **Coursera**, **edX**, **Microsoft Learn**, and **Google Cloud Skills Boost**.
- **New Backend Endpoints**:
  - `GET /api/agentic/providers` — inspect configured free AI providers
  - `POST /api/agentic/generate` — unified multi-provider generation with fallback
  - `POST /api/agentic/automate-course` — autonomous tiered course package generator (curriculum + XP/badges + Mermaid diagram)
  - `GET /api/skills` — `skills.sh` registry metadata & install commands
  - `GET /api/standards/frameworks` — pedagogical alignment & Levels 1–5 tier specs
- **Updated `/api/health`** — reports `hasAnyFreeProvider` and active `providers[]` list alongside `hasGeminiKey`.
- **Companion Open-Source MCP / CLI / SDK / Python API:** [shadilytn/lmdpro-elearning-mcp](https://github.com/shadilytn/lmdpro-elearning-mcp)

## Quickstart

```bash
npm install
cp .env.example .env   # add one or more free AI provider keys (Groq, Gemini, OpenRouter, Cloudflare, or Ollama)
npm run dev            # starts Express + Vite on http://localhost:3000
npm run lint           # TypeScript type-check
npm run build          # production Vite + server bundle
```

## Install LMDpro Agent Skills (`skills.sh`)

```bash
npx skills add shadilytn/lmdpro-elearning-mcp
```
