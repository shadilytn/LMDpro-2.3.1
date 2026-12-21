/**
 * @lmdpro/sdk — Zero-dependency TypeScript SDK for LMDpro API, MCP HTTP, and Agentic AI.
 */

export interface LMDproSDKConfig {
  baseUrl: string;
  apiKey?: string;
}

export class LMDproSDK {
  private readonly baseUrl: string;
  private readonly apiKey?: string;

  constructor(config: LMDproSDKConfig) {
    this.baseUrl = config.baseUrl.replace(/\/+$/, "");
    this.apiKey = config.apiKey;
  }

  private headers(): Record<string, string> {
    const h: Record<string, string> = { "Content-Type": "application/json" };
    if (this.apiKey) h.Authorization = `Bearer ${this.apiKey}`;
    return h;
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const resp = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: { ...this.headers(), ...(init.headers as Record<string, string> | undefined) },
    });
    if (!resp.ok) {
      throw new Error(`LMDpro API HTTP ${resp.status}: ${await resp.text()}`);
    }
    return (await resp.json()) as T;
  }

  health() {
    return this.request<Record<string, unknown>>("/health");
  }

  analyze(sourceText: string) {
    return this.request<Record<string, unknown>>("/v1/analyze", {
      method: "POST",
      body: JSON.stringify({ source_text: sourceText }),
    });
  }

  buildCurriculum(sourceText: string, major = "AI & Data Science", academicLevel = "all-tiers") {
    return this.request<Record<string, unknown>>("/v1/curriculum", {
      method: "POST",
      body: JSON.stringify({ source_text: sourceText, major, academic_level: academicLevel }),
    });
  }

  buildAssessment(sourceText: string, numQuestions = 5, bloomLevels?: string[]) {
    return this.request<Record<string, unknown>>("/v1/assessments", {
      method: "POST",
      body: JSON.stringify({ source_text: sourceText, num_questions: numQuestions, bloom_levels: bloomLevels }),
    });
  }

  automate(sourceText: string, major = "AI & Data Science", goal = "Build a complete tiered course package") {
    return this.request<Record<string, unknown>>("/v1/automate", {
      method: "POST",
      body: JSON.stringify({ source_text: sourceText, major, goal }),
    });
  }

  dbStats() {
    return this.request<Record<string, unknown>>("/v1/db/stats");
  }

  dbSearch(query: string, limit = 25) {
    return this.request<Record<string, unknown>>(`/v1/db/search?q=${encodeURIComponent(query)}&limit=${limit}`);
  }

  connectors() {
    return this.request<Record<string, unknown>>("/v1/connectors");
  }

  lmsPresets() {
    return this.request<Record<string, unknown>>("/v1/lms/presets");
  }

  exportBlogCatalog(limit = 60) {
    return this.request<Record<string, unknown>>(`/v1/blog/export?limit=${limit}`);
  }

  mcpCall(method: string, params: Record<string, unknown> = {}, id: number | string = 1) {
    return this.request<Record<string, unknown>>("/mcp", {
      method: "POST",
      body: JSON.stringify({ jsonrpc: "2.0", id, method, params }),
    });
  }

  notebooklmStudio(title: string, sources: Array<{ title?: string; content: string }>, persist = true) {
    return this.request<Record<string, unknown>>("/v1/notebooklm/studio", {
      method: "POST",
      body: JSON.stringify({ title, sources, persist }),
    });
  }

  notebooklmAsk(question: string, sources: Array<{ title?: string; content: string }>) {
    return this.request<Record<string, unknown>>("/v1/notebooklm/ask", {
      method: "POST",
      body: JSON.stringify({ question, sources }),
    });
  }

  videoStoryboard(title: string, sourceText: string, targetSeconds = 45) {
    return this.request<Record<string, unknown>>("/v1/video/storyboard", {
      method: "POST",
      body: JSON.stringify({ title, source_text: sourceText, target_seconds: targetSeconds }),
    });
  }

  sandboxStatus() {
    return this.request<Record<string, unknown>>("/v1/sandbox/status");
  }

  sandboxExecute(code: string, timeoutSec = 5, memoryMb = 128) {
    return this.request<Record<string, unknown>>("/v1/sandbox/execute", {
      method: "POST",
      body: JSON.stringify({ code, timeout_sec: timeoutSec, memory_mb: memoryMb }),
    });
  }

  colabStatus() {
    return this.request<Record<string, unknown>>("/v1/colab/status");
  }

  colabNotebook(title: string, sourceText: string, outputPath?: string) {
    return this.request<Record<string, unknown>>("/v1/colab/notebook", {
      method: "POST",
      body: JSON.stringify({ title, source_text: sourceText, output_path: outputPath }),
    });
  }
}
