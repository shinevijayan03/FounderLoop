import type { FounderLoopSnapshot } from "@/lib/contracts";

/**
 * A deterministic, typed, synthetic review fixture. It is not production data.
 * Values intentionally match the frozen FounderLoop golden-path contract.
 */
export const DETERMINISTIC_SYNTHETIC_FIXTURE: FounderLoopSnapshot = {
  metadata: {
    source: "deterministic_fixture",
    label: "DEMO DATA · DETERMINISTIC SYNTHETIC FIXTURE",
    provider: "Deterministic offline provider",
    templateVersion: "founderloop-demo-v1",
    generatedAt: "2026-07-22T10:42:00Z",
    watermark: "Synthetic snapshot · 10:42 UTC",
    state: "fresh"
  },
  northStar: { label: "Tasks shipped per active user", value: "11.8", target: "> 12.5" },
  metrics: [
    {
      id: "completion",
      label: "Task completion rate",
      displayValue: "76%",
      change: "↓ 12% W4 retention",
      detail: "23 of 30 initiated tasks completed",
      tone: "warning",
      series: [
        { label: "Mon", value: 84 }, { label: "Tue", value: 82 }, { label: "Wed", value: 80 },
        { label: "Thu", value: 77 }, { label: "Fri", value: 76 }
      ]
    },
    {
      id: "groundedness",
      label: "AI groundedness",
      displayValue: "0.94",
      change: "14 cited signals",
      detail: "28 of 30 evaluated outputs met rubric",
      tone: "success",
      series: [
        { label: "Mon", value: 90 }, { label: "Tue", value: 91 }, { label: "Wed", value: 93 },
        { label: "Thu", value: 93 }, { label: "Fri", value: 94 }
      ]
    },
    {
      id: "cost",
      label: "Cost per completed task",
      displayValue: "$0.39",
      change: "↑ $0.19 over ceiling",
      detail: "$11.70 across 30 synthetic tasks",
      tone: "danger",
      series: [
        { label: "Mon", value: 24 }, { label: "Tue", value: 26 }, { label: "Wed", value: 31 },
        { label: "Thu", value: 35 }, { label: "Fri", value: 39 }
      ]
    }
  ],
  anomalies: [
    {
      id: "ANM-0007",
      title: "Context-switch abandonment",
      description: "Enterprise users receive an answer, switch tools, then fail to complete the intended task.",
      supportingSignals: 14,
      contrarySignals: 2,
      severity: "high"
    },
    {
      id: "ANM-0008",
      title: "Approval hand-off latency",
      description: "Review waits exceed the interaction window for a small cohort.",
      supportingSignals: 6,
      contrarySignals: 3,
      severity: "medium"
    }
  ],
  graph: {
    nodes: [
      {
        id: "cohort-enterprise",
        label: "Enterprise cohort",
        type: "cohort",
        summary: "Thirty synthetic enterprise sessions in the seven-day review window.",
        sourceType: "cohort projection",
        occurredAt: "2026-07-22T10:38:00Z",
        redacted: true,
        checksum: "sha256:29a4…7d12",
        supporting: 14,
        contrary: 2
      },
      {
        id: "signal-switch",
        label: "Tool-switch signal",
        type: "signal",
        summary: "Users opened a second tool within 20 seconds of receiving a generated answer.",
        sourceType: "telemetry",
        occurredAt: "2026-07-22T10:39:00Z",
        redacted: true,
        checksum: "sha256:d100…0a88",
        supporting: 9,
        contrary: 1
      },
      {
        id: "anomaly-abandonment",
        label: "Abandonment anomaly",
        type: "anomaly",
        summary: "Completion fell below its 80% intervention threshold.",
        sourceType: "eval_result",
        occurredAt: "2026-07-22T10:40:00Z",
        redacted: true,
        checksum: "sha256:b421…9c31",
        supporting: 14,
        contrary: 2
      },
      {
        id: "insight-bounded",
        label: "Bounded-action insight",
        type: "insight",
        summary: "A reversible in-workflow draft may reduce the observed context switch.",
        sourceType: "interview_transcript",
        occurredAt: "2026-07-22T10:41:00Z",
        redacted: true,
        checksum: "sha256:ce90…2e41",
        supporting: 5,
        contrary: 1
      }
    ],
    edges: [
      { id: "edge-1", source: "signal-switch", target: "cohort-enterprise", relation: "OBSERVED_IN" },
      { id: "edge-2", source: "signal-switch", target: "anomaly-abandonment", relation: "SUPPORTS" },
      { id: "edge-3", source: "anomaly-abandonment", target: "insight-bounded", relation: "SUPPORTS" },
      { id: "edge-4", source: "cohort-enterprise", target: "insight-bounded", relation: "CONTRADICTS" }
    ]
  },
  arena: {
    id: "arena-demo-000047",
    hypothesisId: "HYP-000047",
    problemStatement: "Reduce context-switch abandonment with a reversible in-workflow next step.",
    supportingEvidence: 14,
    contraryEvidence: 2,
    provider: "Deterministic offline provider",
    templateVersion: "arena-v1",
    variants: [
      { kind: "A", name: "Prompt", mode: "Prompt only", completion: 0.76, gain: "Baseline", failure: null, cost: 0.08, controls: "No tools", ruleResult: "Fallback", selected: false },
      { kind: "B", name: "Guided", mode: "Guided prefill", completion: 0.84, gain: "+8 percentage points", failure: null, cost: 0.14, controls: "User click required", ruleResult: "Fallback B", selected: false },
      { kind: "C", name: "Bounded", mode: "Bounded agent", completion: 0.92, gain: "+16 percentage points", failure: 0.04, cost: 0.39, controls: "Approval + 5 steps", ruleResult: "ITERATE", selected: true }
    ],
    verdict: "ITERATE",
    selectedVariant: "C",
    explanation: "C improves completion over B and stays within the 5% failure boundary, but its $0.39 cost exceeds the inclusive $0.20 ship ceiling.",
    rollout: "5% staged rollout · human approval required",
    fallback: "B"
  },
  recorder: {
    sessionId: "SESSION-DEMO-0047",
    correlationId: "run_demo_0047",
    totalDurationMs: 2840,
    totalCostUsd: 0.39,
    events: [
      { id: "evt-1", label: "Intent", summary: "Reduce context-switch abandonment", timestamp: "10:42:01.000Z", durationMs: 18, costUsd: 0, status: "complete" },
      { id: "evt-2", label: "Retrieval", summary: "14 supporting and 2 contrary signals attached", timestamp: "10:42:01.018Z", durationMs: 214, costUsd: 0, status: "complete" },
      { id: "evt-3", label: "Model", summary: "Bounded draft generated from evidence", timestamp: "10:42:01.232Z", durationMs: 1080, costUsd: 0.21, status: "complete" },
      { id: "evt-4", label: "Tool proposal", summary: "demo.create_draft proposed; no external mutation", timestamp: "10:42:02.312Z", durationMs: 56, costUsd: 0, status: "complete" },
      { id: "evt-5", label: "Approval", summary: "Synthetic approval scope verified", timestamp: "10:42:02.368Z", durationMs: 311, costUsd: 0, status: "complete" },
      { id: "evt-6", label: "Outcome", summary: "Draft reviewed and task marked complete", timestamp: "10:42:02.679Z", durationMs: 161, costUsd: 0.18, status: "complete" },
      { id: "evt-7", label: "Evaluation", summary: "DR-001 selected ITERATE / C", timestamp: "10:42:02.840Z", durationMs: 0, costUsd: 0, status: "complete" }
    ]
  },
  decisions: [
    {
      id: "DEC-000047",
      createdAt: "2026-07-22T10:42:03Z",
      verdict: "ITERATE",
      selectedVariant: "C",
      rationale: "Stage the completion gain while reducing cost below the ship ceiling.",
      previousHash: "sha256:0000…9b2e",
      recordHash: "sha256:84cc…f031",
      chainStatus: "verified",
      evidence: "14 supporting signals · 2 contrary signals · HYP-000047",
      guardrails: "5% rollout · human approval · fallback B · max 5 steps",
      packageStatus: "Local execution package ready"
    },
    {
      id: "DEC-000046",
      createdAt: "2026-07-21T16:12:00Z",
      verdict: "SHIP",
      selectedVariant: "B",
      rationale: "Guided action met completion and cost constraints.",
      previousHash: "sha256:0000…70ad",
      recordHash: "sha256:16fa…9b2e",
      chainStatus: "verified",
      evidence: "11 supporting signals · 1 contrary signal · HYP-000046",
      guardrails: "User click required · no tool invocation",
      packageStatus: "Package archived"
    }
  ]
};
