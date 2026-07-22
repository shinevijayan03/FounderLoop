import "server-only";

import { unstable_noStore as noStore } from "next/cache";

import type { FounderLoopSnapshot } from "@/lib/contracts";
import { DETERMINISTIC_SYNTHETIC_FIXTURE } from "@/lib/fixture";

function isSnapshot(value: unknown): value is FounderLoopSnapshot {
  if (!value || typeof value !== "object") return false;
  const candidate = value as Partial<FounderLoopSnapshot>;
  return Boolean(
    candidate.metadata &&
      candidate.northStar &&
      Array.isArray(candidate.metrics) &&
      Array.isArray(candidate.anomalies) &&
      candidate.graph &&
      candidate.arena &&
      candidate.recorder &&
      Array.isArray(candidate.decisions)
  );
}

function fallback(reason?: string): FounderLoopSnapshot {
  if (!reason) return DETERMINISTIC_SYNTHETIC_FIXTURE;
  return {
    ...DETERMINISTIC_SYNTHETIC_FIXTURE,
    metadata: {
      ...DETERMINISTIC_SYNTHETIC_FIXTURE.metadata,
      state: "stale",
      fallbackReason: reason
    }
  };
}

export async function loadFounderLoopSnapshot(): Promise<FounderLoopSnapshot> {
  noStore();
  const configuredBase = process.env.FOUNDERLOOP_API_URL?.trim();
  if (!configuredBase) return fallback();

  try {
    const base = new URL(configuredBase);
    if (base.protocol !== "http:" && base.protocol !== "https:") {
      return fallback("API URL must use HTTP or HTTPS; showing the deterministic fixture.");
    }
    const endpoint = new URL("api/v1/demo/golden-path", `${base.toString().replace(/\/$/, "")}/`);
    const response = await fetch(endpoint, {
      cache: "no-store",
      headers: { accept: "application/json" },
      signal: AbortSignal.timeout(2500)
    });
    if (!response.ok) {
      return fallback(`API returned ${response.status}; showing the deterministic fixture.`);
    }
    const payload: unknown = await response.json();
    const candidate = payload && typeof payload === "object" && "data" in payload
      ? (payload as { data: unknown }).data
      : payload;
    if (!isSnapshot(candidate)) {
      return fallback("API response did not match the UI snapshot contract; showing the deterministic fixture.");
    }
    return {
      ...candidate,
      metadata: {
        ...candidate.metadata,
        source: "api_served_fixture",
        label: "API-SERVED SYNTHETIC DEMO DATA"
      }
    };
  } catch {
    return fallback("API unavailable; showing the deterministic fixture.");
  }
}
