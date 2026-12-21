---
name: agentic-tutor-automation
description: >-
  Orchestrate autonomous eLearning automations using free/open-source agentic AI APIs
  (Groq, Google Gemini AI Studio, OpenRouter :free, Cloudflare Workers AI, Ollama) with safe fallback.
---

# Autonomous Agentic Tutor Automation Protocol

1. Check active free providers first with `provider_status` (or `lmdpro doctor`).
2. Route latency-sensitive steps (hints, Socratic turns, quizzes) to fast tiers (Groq / Gemini Flash).
3. Route heavy synthesis/curriculum tasks to long-context tiers (Gemini Flash / OpenRouter :free).
4. Always preserve graceful degradation: if a free provider hits `429` or is offline, fall back automatically through the router chain and finally to the deterministic academic engine.
5. Never hardcode API keys inside prompts, code, or git commits.
