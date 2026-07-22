"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { AlertTriangle, ArrowRight, Check, Clock3, Search, Sparkles, X } from "lucide-react";
import Link from "next/link";
import { Area, AreaChart, ResponsiveContainer } from "recharts";

import { DataOriginBanner, PageHeading, SectionHeading, StatusPill } from "@/components/shared";
import type { FounderLoopSnapshot, MetricCard } from "@/lib/contracts";

function Metric({ metric }: { readonly metric: MetricCard }) {
  const color = metric.tone === "success" ? "#12825c" : metric.tone === "danger" ? "#be3737" : "#b5690c";
  return (
    <article className="panel min-w-0 overflow-hidden p-5">
      <div className="flex items-start justify-between gap-3"><p className="text-sm font-bold text-muted">{metric.label}</p><StatusPill tone={metric.tone}>{metric.tone === "success" ? "On track" : metric.tone === "danger" ? "Over limit" : "Watch"}</StatusPill></div>
      <p className="metric-number mt-4 text-3xl font-extrabold">{metric.displayValue}</p>
      <p className="mt-1 text-xs font-bold text-muted">{metric.change}</p>
      <div className="mt-4 h-12" aria-hidden="true"><ResponsiveContainer width="100%" height="100%"><AreaChart data={[...metric.series]}><defs><linearGradient id={`fill-${metric.id}`} x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor={color} stopOpacity={0.28} /><stop offset="95%" stopColor={color} stopOpacity={0} /></linearGradient></defs><Area type="monotone" dataKey="value" stroke={color} strokeWidth={2} fill={`url(#fill-${metric.id})`} isAnimationActive={false} /></AreaChart></ResponsiveContainer></div>
      <p className="mt-2 text-xs leading-5 text-muted">{metric.detail}</p>
    </article>
  );
}

function InvestigationDialog({ anomalyTitle }: { readonly anomalyTitle: string }) {
  return (
    <Dialog.Root>
      <Dialog.Trigger asChild><button className="button-primary"><Search aria-hidden="true" size={17} />Investigate active anomaly</button></Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-ink/45 backdrop-blur-sm" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 max-h-[90vh] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-xl border border-line bg-surface p-6 shadow-2xl">
          <div className="flex items-start justify-between gap-4"><div><p className="eyebrow">Investigation complete</p><Dialog.Title className="mt-2 text-xl font-extrabold">Evidence bundle prepared</Dialog.Title><Dialog.Description className="mt-2 text-sm leading-6 text-muted">The deterministic provider traced {anomalyTitle.toLowerCase()} without making an external call.</Dialog.Description></div><Dialog.Close className="button-ghost !size-11 !p-0" aria-label="Close investigation"><X aria-hidden="true" size={20} /></Dialog.Close></div>
          <ol className="mt-6 space-y-3" aria-label="Investigation stages">
            {["14 supporting signals linked", "2 contrary signals retained", "HYP-000047 prepared with provenance"].map((stage, index) => <li key={stage} className="flex items-center gap-3 rounded-lg border border-line bg-raised p-3 text-sm font-semibold"><span className="grid size-7 shrink-0 place-items-center rounded-full bg-success/10 text-success"><Check aria-hidden="true" size={15} /></span><span className="flex-1">{stage}</span><span className="text-xs text-muted">0{index + 1}</span></li>)}
          </ol>
          <div role="status" aria-live="polite" className="mt-4 rounded-lg border border-success/20 bg-success/5 p-3 text-sm text-success">Investigation ready for evidence review.</div>
          <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end"><Dialog.Close className="button-secondary">Stay on overview</Dialog.Close><Dialog.Close asChild><Link href="/evidence" className="button-primary">Review evidence graph<ArrowRight aria-hidden="true" size={16} /></Link></Dialog.Close></div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function DashboardView({ snapshot }: { readonly snapshot: FounderLoopSnapshot }) {
  const active = snapshot.anomalies[0];
  return (
    <>
      <PageHeading eyebrow="Overview" title="Turn product signals into bounded decisions." description="A single evidence-bound view of product efficiency, AI quality, and unit economics." actions={<InvestigationDialog anomalyTitle={active?.title ?? "active anomaly"} />} />
      <DataOriginBanner metadata={snapshot.metadata} />

      <section aria-labelledby="north-star-heading" className="panel mb-4 overflow-hidden p-5 sm:p-6">
        <div className="flex flex-col gap-5 md:flex-row md:items-center md:justify-between">
          <div><p className="eyebrow">North-star metric</p><h2 id="north-star-heading" className="mt-2 text-lg font-extrabold">{snapshot.northStar.label}</h2><p className="mt-1 text-sm text-muted">Active seven-day enterprise cohort</p></div>
          <div className="flex items-end gap-5"><div><p className="metric-number text-5xl font-black">{snapshot.northStar.value}</p><p className="mt-1 text-xs font-semibold text-muted">TST / active user</p></div><div className="border-l border-line pl-5"><p className="text-xs font-semibold text-muted">Target</p><p className="metric-number mt-1 text-lg font-extrabold text-success">{snapshot.northStar.target}</p></div></div>
        </div>
      </section>

      <section aria-labelledby="metric-heading"><h2 id="metric-heading" className="sr-only">Product health metrics</h2><div className="grid gap-4 md:grid-cols-3">{snapshot.metrics.map((metric) => <Metric key={metric.id} metric={metric} />)}</div></section>

      <div className="mt-4 grid gap-4 xl:grid-cols-[1.45fr_1fr]">
        <section className="panel p-5 sm:p-6" aria-labelledby="anomaly-heading">
          <SectionHeading title="Evidence-backed anomalies" description="Ranked by impact and source coverage" action={<StatusPill tone="warning">{snapshot.anomalies.length} active</StatusPill>} />
          <div className="mt-5 divide-y divide-line">
            {snapshot.anomalies.map((anomaly) => <article key={anomaly.id} className="grid gap-3 py-4 first:pt-0 sm:grid-cols-[auto_1fr_auto] sm:items-start"><span className={`mt-0.5 grid size-9 place-items-center rounded-lg ${anomaly.severity === "high" ? "bg-danger/10 text-danger" : "bg-warning/10 text-warning"}`}><AlertTriangle aria-hidden="true" size={18} /></span><div><h3 className="font-extrabold">{anomaly.title}</h3><p className="mt-1 text-sm leading-6 text-muted">{anomaly.description}</p><p className="mt-2 text-xs font-bold text-muted">{anomaly.supportingSignals} supporting · {anomaly.contrarySignals} contrary</p></div><Link href="/evidence" className="button-secondary">Inspect<span className="sr-only"> {anomaly.title}</span><ArrowRight aria-hidden="true" size={15} /></Link></article>)}
          </div>
        </section>

        <section className="panel p-5 sm:p-6" aria-labelledby="recent-heading">
          <SectionHeading title="Recent decisions" description="Immutable ledger activity" action={<Link href="/decisions" className="text-xs font-extrabold text-brand hover:underline">View ledger</Link>} />
          <div className="mt-5 space-y-3">{snapshot.decisions.map((decision) => <Link href="/decisions" key={decision.id} className="block rounded-lg border border-line bg-raised p-4 hover:border-brand/40"><div className="flex items-center justify-between gap-3"><span className="text-sm font-extrabold">{decision.id}</span><StatusPill tone={decision.verdict === "ITERATE" ? "warning" : "success"}>{decision.verdict}</StatusPill></div><p className="mt-2 text-sm text-muted">Selected variant <strong className="text-ink">{decision.selectedVariant}</strong></p><div className="mt-3 flex items-center gap-2 text-xs font-semibold text-success"><Check aria-hidden="true" size={14} />Chain {decision.chainStatus}</div></Link>)}</div>
          <div className="mt-4 flex items-center gap-2 rounded-lg bg-background p-3 text-xs text-muted"><Clock3 aria-hidden="true" size={15} /><span>Last deterministic job completed in 2.84s</span><Sparkles aria-hidden="true" className="ml-auto text-brand" size={15} /></div>
        </section>
      </div>
    </>
  );
}
