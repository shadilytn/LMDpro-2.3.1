/**
 * Free Multi-Provider Agentic AI Router for LMDpro backend.
 *
 * Routes LLM prompts with automatic fallback across zero-cost / open-weight providers:
 * 1. Groq Cloud (GROQ_API_KEY — fast OpenAI-compatible inference)
 * 2. Google Gemini API (GEMINI_API_KEY — AI Studio free tier)
 * 3. OpenRouter (OPENROUTER_API_KEY — :free model fallback chain)
 * 4. Cloudflare Workers AI (CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN)
 * 5. Ollama (OLLAMA_BASE_URL — local offline open weights)
 */

export type ProviderId = "groq" | "gemini" | "openrouter" | "cloudflare" | "ollama";

export interface ProviderStatus {
  id: ProviderId;
  name: string;
  freeTier: boolean;
  configured: boolean;
  defaultModel: string;
}

export interface AgenticGenerateRequest {
  prompt: string;
  systemInstruction?: string;
  jsonMode?: boolean;
  preferredProvider?: ProviderId;
  timeoutMs?: number;
}

export interface AgenticGenerateResult {
  success: boolean;
  text: string;
  provider: ProviderId | "deterministic_fallback";
  model: string;
  attemptedProviders: string[];
  error?: string;
}

const OPENROUTER_FREE_CHAIN = [
  "openrouter/free",
  "google/gemma-4-31b-it:free",
  "google/gemma-4-26b-a4b-it:free",
  "nvidia/nemotron-3.5-lightning:free",
  "z-ai/glm-5.3:free",
];

function getPreferredOrder(): ProviderId[] {
  const raw = process.env.LMDPRO_AI_ORDER || "groq,gemini,openrouter,cloudflare,ollama";
  const valid = new Set<ProviderId>(["groq", "gemini", "openrouter", "cloudflare", "ollama"]);
  return raw
    .split(",")
    .map((p) => p.trim().toLowerCase() as ProviderId)
    .filter((p) => valid.has(p));
}

export function getFreeProviderStatuses(): ProviderStatus[] {
  const hasGemini = Boolean(
    process.env.GEMINI_API_KEY && process.env.GEMINI_API_KEY !== "MY_GEMINI_API_KEY",
  );
  return [
    {
      id: "groq",
      name: "Groq Cloud (OpenAI-compatible)",
      freeTier: true,
      configured: Boolean(process.env.GROQ_API_KEY),
      defaultModel: process.env.GROQ_MODEL || "llama-3.3-70b-versatile",
    },
    {
      id: "gemini",
      name: "Google Gemini API (AI Studio)",
      freeTier: true,
      configured: hasGemini,
      defaultModel: process.env.GEMINI_MODEL || "gemini-2.5-flash",
    },
    {
      id: "openrouter",
      name: "OpenRouter (:free router)",
      freeTier: true,
      configured: Boolean(process.env.OPENROUTER_API_KEY),
      defaultModel: process.env.OPENROUTER_MODEL || OPENROUTER_FREE_CHAIN[0],
    },
    {
      id: "cloudflare",
      name: "Cloudflare Workers AI",
      freeTier: true,
      configured: Boolean(process.env.CLOUDFLARE_API_TOKEN && process.env.CLOUDFLARE_ACCOUNT_ID),
      defaultModel: process.env.CLOUDFLARE_AI_MODEL || "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
    },
    {
      id: "ollama",
      name: "Ollama (Local Open Weights)",
      freeTier: true,
      configured: Boolean(process.env.OLLAMA_BASE_URL),
      defaultModel: process.env.OLLAMA_MODEL || "llama3.2",
    },
  ];
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function callOpenAICompat(
  url: string,
  apiKey: string,
  model: string,
  req: AgenticGenerateRequest,
  extraHeaders: Record<string, string> = {},
): Promise<string> {
  const messages: Array<{ role: string; content: string }> = [];
  if (req.systemInstruction) {
    messages.push({ role: "system", content: req.systemInstruction });
  }
  messages.push({ role: "user", content: req.prompt });

  const body: Record<string, unknown> = { model, messages, temperature: 0.3 };
  if (req.jsonMode) {
    body.response_format = { type: "json_object" };
  }

  const resp = await fetchWithTimeout(
    url,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json",
        ...extraHeaders,
      },
      body: JSON.stringify(body),
    },
    req.timeoutMs ?? 30000,
  );
  if (!resp.ok) {
    throw new Error(`HTTP ${resp.status}: ${(await resp.text()).slice(0, 240)}`);
  }
  const data = (await resp.json()) as { choices?: Array<{ message?: { content?: string } }> };
  const text = data.choices?.[0]?.message?.content;
  if (!text) throw new Error("Empty response from provider");
  return text;
}

async function invokeProvider(id: ProviderId, req: AgenticGenerateRequest): Promise<{ text: string; model: string }> {
  const timeoutMs = req.timeoutMs ?? 30000;

  if (id === "groq") {
    const apiKey = process.env.GROQ_API_KEY || "";
    const model = process.env.GROQ_MODEL || "llama-3.3-70b-versatile";
    const text = await callOpenAICompat("https://api.groq.com/openai/v1/chat/completions", apiKey, model, req);
    return { text, model };
  }

  if (id === "gemini") {
    const apiKey = process.env.GEMINI_API_KEY || "";
    const model = process.env.GEMINI_MODEL || "gemini-2.5-flash";
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`;
    const body: Record<string, unknown> = {
      contents: [{ role: "user", parts: [{ text: req.prompt }] }],
      generationConfig: {
        temperature: 0.3,
        ...(req.jsonMode ? { responseMimeType: "application/json" } : {}),
      },
    };
    if (req.systemInstruction) {
      body.systemInstruction = { parts: [{ text: req.systemInstruction }] };
    }
    const resp = await fetchWithTimeout(
      url,
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) },
      timeoutMs,
    );
    if (!resp.ok) throw new Error(`Gemini HTTP ${resp.status}`);
    const data = (await resp.json()) as {
      candidates?: Array<{ content?: { parts?: Array<{ text?: string }> } }>;
    };
    const text = data.candidates?.[0]?.content?.parts?.[0]?.text;
    if (!text) throw new Error("Empty Gemini response");
    return { text, model };
  }

  if (id === "openrouter") {
    const apiKey = process.env.OPENROUTER_API_KEY || "";
    const preferred = process.env.OPENROUTER_MODEL;
    const chain = preferred
      ? [preferred, ...OPENROUTER_FREE_CHAIN.filter((m) => m !== preferred)]
      : OPENROUTER_FREE_CHAIN;
    let lastErr: unknown;
    for (const model of chain) {
      try {
        const text = await callOpenAICompat(
          "https://openrouter.ai/api/v1/chat/completions",
          apiKey,
          model,
          req,
          {
            "HTTP-Referer": process.env.LMDPRO_PUBLIC_URL || "https://lmdpro.app",
            "X-Title": "LMDpro Open-Source eLearning Engine",
          },
        );
        return { text, model };
      } catch (err) {
        lastErr = err;
      }
    }
    throw lastErr instanceof Error ? lastErr : new Error("All OpenRouter free models failed");
  }

  if (id === "cloudflare") {
    const accountId = process.env.CLOUDFLARE_ACCOUNT_ID || "";
    const token = process.env.CLOUDFLARE_API_TOKEN || "";
    const model = process.env.CLOUDFLARE_AI_MODEL || "@cf/meta/llama-3.3-70b-instruct-fp8-fast";
    const url = `https://api.cloudflare.com/client/v4/accounts/${accountId}/ai/run/${model}`;
    const messages: Array<{ role: string; content: string }> = [];
    if (req.systemInstruction) messages.push({ role: "system", content: req.systemInstruction });
    messages.push({ role: "user", content: req.prompt });
    const resp = await fetchWithTimeout(
      url,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ messages }),
      },
      timeoutMs,
    );
    if (!resp.ok) throw new Error(`Cloudflare AI HTTP ${resp.status}`);
    const data = (await resp.json()) as { result?: { response?: string } };
    const text = data.result?.response;
    if (!text) throw new Error("Empty Cloudflare AI response");
    return { text, model };
  }

  // Ollama local open-weights
  const base = (process.env.OLLAMA_BASE_URL || "").replace(/\/+$/, "");
  const model = process.env.OLLAMA_MODEL || "llama3.2";
  const resp = await fetchWithTimeout(
    `${base}/api/generate`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model,
        prompt: req.systemInstruction ? `${req.systemInstruction}\n\n${req.prompt}` : req.prompt,
        stream: false,
        ...(req.jsonMode ? { format: "json" } : {}),
      }),
    },
    timeoutMs,
  );
  if (!resp.ok) throw new Error(`Ollama HTTP ${resp.status}`);
  const data = (await resp.json()) as { response?: string };
  if (!data.response) throw new Error("Empty Ollama response");
  return { text: data.response, model };
}

export async function generateWithFreeAgenticRouter(
  req: AgenticGenerateRequest,
): Promise<AgenticGenerateResult> {
  const statuses = getFreeProviderStatuses();
  const configured = new Set(statuses.filter((s) => s.configured).map((s) => s.id));
  let order = getPreferredOrder();
  if (req.preferredProvider) {
    order = [req.preferredProvider, ...order.filter((p) => p !== req.preferredProvider)];
  }

  const attempted: string[] = [];
  for (const id of order) {
    if (!configured.has(id)) continue;
    attempted.push(id);
    try {
      const { text, model } = await invokeProvider(id, req);
      return {
        success: true,
        text,
        provider: id,
        model,
        attemptedProviders: attempted,
      };
    } catch {
      // Fall through cleanly to next free provider
    }
  }

  return {
    success: false,
    text: "",
    provider: "deterministic_fallback",
    model: "local-academic-engine",
    attemptedProviders: attempted,
    error: attempted.length
      ? "All configured free AI providers failed or rate-limited; using deterministic fallback."
      : "No free AI provider keys configured; set GROQ_API_KEY, GEMINI_API_KEY, OPENROUTER_API_KEY, CLOUDFLARE_API_TOKEN, or OLLAMA_BASE_URL.",
  };
}
