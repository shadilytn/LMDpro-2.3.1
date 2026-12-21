/**
 * Developer API Keys & Scoped Token Manager for LMDpro-2.3.2.
 *
 * Security design:
 * - Prefixed tokens (`lmd_live_<hex>`) for easy secret-scanner detection
 * - Raw secret is returned ONCE on creation; only SHA-256 digests are persisted in memory
 * - Least-privilege scopes, expiration timestamps, revocation & per-key rate limiting
 */

import crypto from "crypto";
import type { Request, Response, NextFunction } from "express";

export type DevTokenScope =
  | "courses:read"
  | "courses:write"
  | "courses:publish"
  | "agentic:run"
  | "mcp:invoke"
  | "admin:*";

export interface StoredApiKey {
  id: string;
  name: string;
  prefix: string;
  keyHash: string;
  scopes: DevTokenScope[];
  rateLimitPerMinute: number;
  createdAt: string;
  expiresAt: string | null;
  revokedAt: string | null;
  lastUsedAt: string | null;
  requestCount: number;
}

const keyStore = new Map<string, StoredApiKey>();
const windowCounters = new Map<string, { windowStart: number; count: number }>();

function hashToken(raw: string): string {
  return crypto.createHash("sha256").update(raw).digest("hex");
}

function maskToken(raw: string): string {
  return `${raw.slice(0, 13)}…${raw.slice(-4)}`;
}

export function createDeveloperApiKey(options: {
  name: string;
  scopes?: DevTokenScope[];
  expiresInDays?: number | null;
  rateLimitPerMinute?: number;
}): { token: string; record: Omit<StoredApiKey, "keyHash"> } {
  const id = `key_${crypto.randomBytes(6).toString("hex")}`;
  const raw = `lmd_live_${crypto.randomBytes(24).toString("hex")}`;
  const now = new Date();
  const expiresAt =
    options.expiresInDays && options.expiresInDays > 0
      ? new Date(now.getTime() + options.expiresInDays * 86400 * 1000).toISOString()
      : null;

  const stored: StoredApiKey = {
    id,
    name: options.name.trim() || "Untitled Developer Key",
    prefix: maskToken(raw),
    keyHash: hashToken(raw),
    scopes: options.scopes && options.scopes.length > 0 ? options.scopes : ["courses:read", "agentic:run"],
    rateLimitPerMinute: Math.max(5, Math.min(600, options.rateLimitPerMinute ?? 60)),
    createdAt: now.toISOString(),
    expiresAt,
    revokedAt: null,
    lastUsedAt: null,
    requestCount: 0,
  };

  keyStore.set(id, stored);
  const { keyHash: _omit, ...safeRecord } = stored;
  return { token: raw, record: safeRecord };
}

export function listDeveloperApiKeys(): Array<Omit<StoredApiKey, "keyHash">> {
  return Array.from(keyStore.values()).map(({ keyHash: _omit, ...safe }) => safe);
}

export function revokeDeveloperApiKey(id: string): boolean {
  const entry = keyStore.get(id);
  if (!entry || entry.revokedAt) return false;
  entry.revokedAt = new Date().toISOString();
  return true;
}

export function verifyDeveloperApiKey(
  rawToken: string,
  requiredScope?: DevTokenScope,
): { ok: true; key: StoredApiKey } | { ok: false; status: number; error: string } {
  if (!rawToken || !rawToken.startsWith("lmd_live_")) {
    return { ok: false, status: 401, error: "Invalid developer token format (expected lmd_live_...)." };
  }
  const digest = hashToken(rawToken);
  const entry = Array.from(keyStore.values()).find((k) => {
    const a = Buffer.from(k.keyHash, "hex");
    const b = Buffer.from(digest, "hex");
    return a.length === b.length && crypto.timingSafeEqual(a, b);
  });

  if (!entry) return { ok: false, status: 401, error: "Developer token not recognized." };
  if (entry.revokedAt) return { ok: false, status: 403, error: "Developer token has been revoked." };
  if (entry.expiresAt && Date.now() > Date.parse(entry.expiresAt)) {
    return { ok: false, status: 403, error: "Developer token has expired." };
  }
  if (requiredScope && !entry.scopes.includes("admin:*") && !entry.scopes.includes(requiredScope)) {
    return { ok: false, status: 403, error: `Missing required scope: ${requiredScope}` };
  }

  // Sliding 60s window rate limit
  const now = Date.now();
  const win = windowCounters.get(entry.id);
  if (!win || now - win.windowStart >= 60_000) {
    windowCounters.set(entry.id, { windowStart: now, count: 1 });
  } else if (win.count >= entry.rateLimitPerMinute) {
    return { ok: false, status: 429, error: `Token rate limit exceeded (${entry.rateLimitPerMinute}/min).` };
  } else {
    win.count += 1;
  }

  entry.lastUsedAt = new Date().toISOString();
  entry.requestCount += 1;
  return { ok: true, key: entry };
}

export function requireDevScope(scope: DevTokenScope) {
  return (req: Request, res: Response, next: NextFunction) => {
    const auth = req.headers.authorization || "";
    const token = auth.startsWith("Bearer ") ? auth.slice(7).trim() : String(req.headers["x-lmdpro-api-key"] || "");
    const check = verifyDeveloperApiKey(token, scope);
    if (!check.ok) {
      return res.status(check.status).json({ error: check.error });
    }
    (req as any).devApiKey = check.key;
    next();
  };
}
