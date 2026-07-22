import { ArrowRight, Bot, CheckCircle2, Gauge, LockKeyhole, Shield, Sparkles } from "lucide-react";
import Link from "next/link";

import { DataOriginBanner, PageHeading, StatusPill } from "@/components/shared";
import type { FounderLoopSnapshot, Variant } from "@/lib/contracts";

function MetricRow({ label, children, emphasized = false }: { readonly label: string; readonly children: React.ReactNode; readonly emphasized?: boolean }) {
  return <div className={`border-t border-line py-3 ${emphasized ? "bg-brand/5 -mx-4 px-4" : ""}`}><dt className="text-[0.68rem] font-extrabold uppercase tracking-wider text-muted">{label}</dt><dd className="metric-number mt-1.5 text-sm font-extrabold">{children}</dd></div>;
}

function VariantCard({ variant }: { readonly variant: Variant }) {
  return (
    <article className={`relative overflow-hidden rounded-card border bg-surface p-4 shadow-panel sm:p-5 ${variant.selected ? "border-brand ring-2 ring-brand/15" : "border-line"}`}>
      {variant.selected ? <div className="absolute right-0 top-0 rounded-bl-lg bg-brand px-3 py-1.5 text-[0.65rem] font-black uppercase tracking-wider text-white">Selected</div> : null}
      <div className="flex items-center gap-3 pr-16"><span className={`grid size-10 place-items-center rounded-xl text-lg font-black ${variant.selected ? "bg-brand text-white" : "bg-background text-muted"}`}>{variant.kind}</span><div><h2 className="font-extrabold">{variant.name}</h2><p className="text-xs text-muted">{variant.mode}</p></div></div>
      <dl className="mt-5">
        <MetricRow label="Completion" emphasized><span className="text-2xl">{Math.round(variant.completion * 100)}%</span><span className="ml-2 text-xs text-muted">{variant.gain}</span></MetricRow>
        <MetricRow label="Agent failure">{variant.failure === null ? <span className="text-muted">Not applicable</span> : `${Math.round(variant.failure * 100)}%`}</MetricRow>
        <MetricRow label="Cost / completed task">${variant.cost.toFixed(2)} USD</MetricRow>
        <MetricRow label="Controls"><span className="flex items-center gap-2"><LockKeyhole aria-hidden="true" className="text-success" size={15} />{variant.controls}</span></MetricRow>
        <MetricRow label="DR-001 result"><StatusPill tone={variant.ruleResult === "ITERATE" ? "warning" : "neutral"}>{variant.ruleResult}</StatusPill></MetricRow>
      </dl>
    </article>
  );
}

export function ArenaView({ snapshot }: { readonly snapshot: FounderLoopSnapshot }) {
  const { arena } = snapshot;
  return (
    <>
      <PageHeading eyebrow="Prototype Arena" title="Compare behavior, controls, and economics." description="Three variants run against one deterministic evaluation protocol with raw metrics preserved for DR-001." actions={<Link href={`/recorder/${snapshot.recorder.sessionId}`} className="button-secondary">Open flight recorder<ArrowRight aria-hidden="true" size={16} /></Link>} />
      <DataOriginBanner metadata={snapshot.metadata} />

      <section className="panel mb-4 p-5 sm:p-6" aria-labelledby="hypothesis-title">
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div className="max-w-3xl"><div className="flex flex-wrap items-center gap-2"><StatusPill tone="info">{arena.hypothesisId}</StatusPill><span className="text-xs font-semibold text-muted">AI-generated · {arena.provider} · {arena.templateVersion}</span></div><h2 id="hypothesis-title" className="mt-3 text-xl font-extrabold tracking-tight">{arena.problemStatement}</h2></div>
          <div className="flex shrink-0 gap-2"><span className="rounded-lg bg-success/10 px-3 py-2 text-xs font-extrabold text-success">{arena.supportingEvidence} supporting</span><span className="rounded-lg bg-danger/10 px-3 py-2 text-xs font-extrabold text-danger">{arena.contraryEvidence} contrary</span></div>
        </div>
      </section>

      <section aria-label="Variant comparison">
        <div className="grid gap-4 md:grid-cols-3">{arena.variants.map((variant) => <VariantCard key={variant.kind} variant={variant} />)}</div>
      </section>

      <section className="panel mt-4 overflow-hidden" aria-labelledby="rule-title">
        <div className="grid lg:grid-cols-[1fr_auto]">
          <div className="p-5 sm:p-6">
            <div className="flex items-center gap-2"><Sparkles aria-hidden="true" className="text-brand" size={18} /><p className="eyebrow">Deterministic rule result</p></div>
            <div className="mt-3 flex flex-wrap items-center gap-3"><h2 id="rule-title" className="text-2xl font-black">{arena.verdict}</h2><StatusPill tone="warning">Selected variant {arena.selectedVariant}</StatusPill></div>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-muted">{arena.explanation}</p>
            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-line bg-raised p-3"><Gauge aria-hidden="true" className="text-warning" size={17} /><p className="mt-2 text-xs font-bold text-muted">Rollout</p><p className="mt-1 text-sm font-extrabold">{arena.rollout}</p></div>
              <div className="rounded-lg border border-line bg-raised p-3"><Shield aria-hidden="true" className="text-success" size={17} /><p className="mt-2 text-xs font-bold text-muted">Fallback</p><p className="mt-1 text-sm font-extrabold">Variant {arena.fallback}</p></div>
              <div className="rounded-lg border border-line bg-raised p-3"><Bot aria-hidden="true" className="text-info" size={17} /><p className="mt-2 text-xs font-bold text-muted">External actions</p><p className="mt-1 text-sm font-extrabold">None performed</p></div>
            </div>
          </div>
          <div className="flex min-w-64 flex-col justify-center gap-2 border-t border-line bg-raised p-5 lg:border-l lg:border-t-0">
            <Link href="/evidence" className="button-secondary">Inspect evidence</Link>
            <button className="button-secondary">Review approval scope</button>
            <Link href="/decisions" className="button-primary">Review recorded decision<CheckCircle2 aria-hidden="true" size={16} /></Link>
          </div>
        </div>
      </section>
    </>
  );
}
