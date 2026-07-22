"use client";

import { Check, Clock3, Coins, Fingerprint, Lock, Radio, ShieldCheck } from "lucide-react";
import { useState } from "react";

import { DataOriginBanner, PageHeading, SectionHeading, StatusPill } from "@/components/shared";
import type { FlightEvent, FounderLoopSnapshot } from "@/lib/contracts";

function EventButton({ event, selected, onSelect }: { readonly event: FlightEvent; readonly selected: boolean; readonly onSelect: () => void }) {
  return (
    <li className="relative pl-11 before:absolute before:bottom-[-1.5rem] before:left-[1.05rem] before:top-9 before:w-px before:bg-line last:before:hidden">
      <span className={`absolute left-0 top-1 grid size-9 place-items-center rounded-full border-4 border-surface ${event.status === "complete" ? "bg-success text-white" : event.status === "pending" ? "bg-warning text-white" : "bg-danger text-white"}`}><Check aria-hidden="true" size={15} /></span>
      <button onClick={onSelect} aria-pressed={selected} className={`w-full rounded-lg border p-4 text-left transition ${selected ? "border-brand bg-brand/5 ring-2 ring-brand/10" : "border-line bg-surface hover:border-brand/40"}`}>
        <span className="flex flex-wrap items-start justify-between gap-2"><span><strong className="block text-sm">{event.label}</strong><span className="mt-1 block text-xs leading-5 text-muted">{event.summary}</span></span><span className="metric-number rounded-md bg-background px-2 py-1 text-xs font-bold text-muted">{event.timestamp}</span></span>
      </button>
    </li>
  );
}

export function RecorderView({ snapshot }: { readonly snapshot: FounderLoopSnapshot }) {
  const { recorder } = snapshot;
  const [selectedId, setSelectedId] = useState(recorder.events[0]?.id ?? "");
  const selected = recorder.events.find((event) => event.id === selectedId) ?? recorder.events[0];
  return (
    <>
      <PageHeading eyebrow="Product Flight Recorder" title="Inspect intent-to-outcome causality." description="A safe, ordered trace of the deterministic review run—summaries only, with no raw prompts or user identifiers." />
      <DataOriginBanner metadata={snapshot.metadata} />

      <section className="panel mb-4 p-5 sm:p-6" aria-label="Run summary">
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
          <div><p className="text-xs font-bold uppercase tracking-wide text-muted">Session</p><p className="metric-number mt-2 font-mono text-sm font-bold">{recorder.sessionId}</p></div>
          <div><p className="text-xs font-bold uppercase tracking-wide text-muted">Correlation ID</p><p className="metric-number mt-2 flex items-center gap-2 font-mono text-sm font-bold"><Fingerprint aria-hidden="true" size={15} />{recorder.correlationId}</p></div>
          <div><p className="text-xs font-bold uppercase tracking-wide text-muted">Duration</p><p className="metric-number mt-2 flex items-center gap-2 text-xl font-extrabold"><Clock3 aria-hidden="true" className="text-info" size={18} />{(recorder.totalDurationMs / 1000).toFixed(2)}s</p></div>
          <div><p className="text-xs font-bold uppercase tracking-wide text-muted">Bounded cost</p><p className="metric-number mt-2 flex items-center gap-2 text-xl font-extrabold"><Coins aria-hidden="true" className="text-warning" size={18} />${recorder.totalCostUsd.toFixed(2)}</p></div>
        </div>
      </section>

      <section className="panel overflow-hidden" aria-labelledby="timeline-heading">
        <div className="border-b border-line p-5 sm:p-6"><SectionHeading title="Causal event timeline" description={`${recorder.events.length} ordered spans · select a span for safe detail`} action={<StatusPill tone="success">Trace complete</StatusPill>} /></div>
        <div className="grid lg:grid-cols-[minmax(0,1fr)_22rem]">
          <div className="p-5 sm:p-6"><h2 id="timeline-heading" className="sr-only">Ordered flight events</h2><ol className="space-y-6">{recorder.events.map((event) => <EventButton key={event.id} event={event} selected={selected?.id === event.id} onSelect={() => setSelectedId(event.id)} />)}</ol></div>
          {selected ? <aside aria-label="Selected span details" className="border-t border-line bg-raised p-5 lg:border-l lg:border-t-0 lg:p-6"><div className="flex items-center justify-between gap-2"><p className="eyebrow">Selected span</p><StatusPill tone="success">{selected.status}</StatusPill></div><h2 className="mt-3 text-xl font-extrabold">{selected.label}</h2><p className="mt-3 text-sm leading-6 text-muted">{selected.summary}</p><dl className="mt-6 space-y-4 text-sm"><div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Duration</dt><dd className="metric-number mt-1 font-extrabold">{selected.durationMs} ms</dd></div><div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Attributed cost</dt><dd className="metric-number mt-1 font-extrabold">${selected.costUsd.toFixed(2)} USD</dd></div><div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Sequence</dt><dd className="mt-1 font-extrabold">{recorder.events.findIndex((event) => event.id === selected.id) + 1} of {recorder.events.length}</dd></div></dl><div className="mt-6 rounded-lg border border-success/20 bg-success/5 p-3 text-xs leading-5 text-success"><ShieldCheck aria-hidden="true" className="mr-2 inline" size={15} />Safe summary verified. Raw provider content and identifiers are excluded.</div></aside> : null}
        </div>
        <div className="flex flex-wrap items-center gap-3 border-t border-line bg-ink px-5 py-3 text-xs font-semibold text-white"><Radio aria-hidden="true" className="text-emerald-300" size={15} />Intent → Retrieval → Model → Tool proposal → Approval → Outcome → Evaluation<span className="ml-auto inline-flex items-center gap-1.5 text-slate-300"><Lock aria-hidden="true" size={13} />Causally ordered</span></div>
      </section>
    </>
  );
}
