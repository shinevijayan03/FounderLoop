export type Tone = "success" | "warning" | "danger" | "info" | "neutral";

export interface DataMetadata {
  readonly source: "deterministic_fixture" | "api_served_fixture";
  readonly label: string;
  readonly provider: string;
  readonly templateVersion: string;
  readonly generatedAt: string;
  readonly watermark: string;
  readonly state: "fresh" | "stale" | "partial";
  readonly fallbackReason?: string;
}

export interface MetricPoint {
  readonly label: string;
  readonly value: number;
}

export interface MetricCard {
  readonly id: string;
  readonly label: string;
  readonly displayValue: string;
  readonly change: string;
  readonly detail: string;
  readonly tone: Tone;
  readonly series: readonly MetricPoint[];
}

export interface Anomaly {
  readonly id: string;
  readonly title: string;
  readonly description: string;
  readonly supportingSignals: number;
  readonly contrarySignals: number;
  readonly severity: "high" | "medium" | "low";
}

export interface EvidenceNode {
  readonly id: string;
  readonly label: string;
  readonly type: "cohort" | "signal" | "anomaly" | "insight";
  readonly summary: string;
  readonly sourceType: string;
  readonly occurredAt: string;
  readonly redacted: boolean;
  readonly checksum: string;
  readonly supporting: number;
  readonly contrary: number;
}

export interface EvidenceEdge {
  readonly id: string;
  readonly source: string;
  readonly target: string;
  readonly relation: "OBSERVED_IN" | "SUPPORTS" | "CONTRADICTS";
}

export interface Variant {
  readonly kind: "A" | "B" | "C";
  readonly name: string;
  readonly mode: string;
  readonly completion: number;
  readonly gain: string;
  readonly failure: number | null;
  readonly cost: number;
  readonly controls: string;
  readonly ruleResult: string;
  readonly selected: boolean;
}

export interface Arena {
  readonly id: string;
  readonly hypothesisId: string;
  readonly problemStatement: string;
  readonly supportingEvidence: number;
  readonly contraryEvidence: number;
  readonly provider: string;
  readonly templateVersion: string;
  readonly variants: readonly Variant[];
  readonly verdict: "SHIP" | "ITERATE" | "KILL";
  readonly selectedVariant: "A" | "B" | "C";
  readonly explanation: string;
  readonly rollout: string;
  readonly fallback: "A" | "B" | "C";
}

export interface FlightEvent {
  readonly id: string;
  readonly label: string;
  readonly summary: string;
  readonly timestamp: string;
  readonly durationMs: number;
  readonly costUsd: number;
  readonly status: "complete" | "pending" | "blocked";
}

export interface FlightRecorder {
  readonly sessionId: string;
  readonly correlationId: string;
  readonly totalDurationMs: number;
  readonly totalCostUsd: number;
  readonly events: readonly FlightEvent[];
}

export interface Decision {
  readonly id: string;
  readonly createdAt: string;
  readonly verdict: "SHIP" | "ITERATE" | "KILL";
  readonly selectedVariant: "A" | "B" | "C";
  readonly rationale: string;
  readonly previousHash: string;
  readonly recordHash: string;
  readonly chainStatus: "verified" | "failed";
  readonly evidence: string;
  readonly guardrails: string;
  readonly packageStatus: string;
}

export interface FounderLoopSnapshot {
  readonly metadata: DataMetadata;
  readonly northStar: {
    readonly label: string;
    readonly value: string;
    readonly target: string;
  };
  readonly metrics: readonly MetricCard[];
  readonly anomalies: readonly Anomaly[];
  readonly graph: {
    readonly nodes: readonly EvidenceNode[];
    readonly edges: readonly EvidenceEdge[];
  };
  readonly arena: Arena;
  readonly recorder: FlightRecorder;
  readonly decisions: readonly Decision[];
}
