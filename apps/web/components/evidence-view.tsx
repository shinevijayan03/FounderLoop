"use client";

import * as Tabs from "@radix-ui/react-tabs";
import { ArrowRight, CheckCircle2, GitBranch, List, Network, Search, ShieldCheck } from "lucide-react";
import { useMemo, useState } from "react";

import { DataOriginBanner, PageHeading, SectionHeading, StatusPill } from "@/components/shared";
import type { EvidenceNode, FounderLoopSnapshot } from "@/lib/contracts";

const nodeTone: Record<EvidenceNode["type"], string> = {
  cohort: "border-info/30 bg-info/5 text-info",
  signal: "border-brand/30 bg-brand/5 text-brand",
  anomaly: "border-danger/30 bg-danger/5 text-danger",
  insight: "border-success/30 bg-success/5 text-success"
};

function EvidenceInspector({ node }: { readonly node: EvidenceNode }) {
  return (
    <aside aria-label="Evidence inspector" className="border-t border-line bg-raised p-5 lg:border-l lg:border-t-0 lg:p-6">
      <p className="eyebrow">Evidence inspector</p>
      <div className="mt-3 flex flex-wrap items-center gap-2"><h2 className="text-xl font-extrabold">{node.label}</h2><StatusPill tone={node.type === "anomaly" ? "danger" : node.type === "insight" ? "success" : "info"}>{node.type}</StatusPill></div>
      <p className="mt-3 text-sm leading-6 text-muted">{node.summary}</p>
      <dl className="mt-6 space-y-4 text-sm">
        <div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Evidence balance</dt><dd className="mt-1 font-extrabold">{node.supporting} supporting / {node.contrary} contrary</dd></div>
        <div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Source type</dt><dd className="mt-1 font-semibold">{node.sourceType}</dd></div>
        <div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Occurred at</dt><dd className="metric-number mt-1 font-semibold">{node.occurredAt.replace("T", " · ").replace("Z", " UTC")}</dd></div>
        <div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Privacy</dt><dd className="mt-1 flex items-center gap-2 font-semibold text-success"><ShieldCheck aria-hidden="true" size={15} />{node.redacted ? "Redacted and pseudonymous" : "Not redacted"}</dd></div>
        <div><dt className="text-xs font-bold uppercase tracking-wide text-muted">Checksum</dt><dd className="metric-number mt-1 font-mono text-xs">{node.checksum}</dd></div>
      </dl>
      <button className="button-secondary mt-6 w-full">View source provenance<ArrowRight aria-hidden="true" size={15} /></button>
    </aside>
  );
}

export function EvidenceView({ snapshot }: { readonly snapshot: FounderLoopSnapshot }) {
  const [selectedId, setSelectedId] = useState(snapshot.graph.nodes[2]?.id ?? snapshot.graph.nodes[0]?.id ?? "");
  const [query, setQuery] = useState("");
  const selected = snapshot.graph.nodes.find((node) => node.id === selectedId) ?? snapshot.graph.nodes[0];
  const visibleNodes = useMemo(() => snapshot.graph.nodes.filter((node) => `${node.label} ${node.summary} ${node.type}`.toLowerCase().includes(query.toLowerCase())), [query, snapshot.graph.nodes]);

  if (!selected) return <div role="status" className="panel p-8 text-center text-muted">No evidence is available for this snapshot.</div>;

  return (
    <>
      <PageHeading eyebrow="Evidence" title="Trace every conclusion to its source." description="Explore supporting and contradictory signals through the graph or its keyboard-equivalent list." />
      <DataOriginBanner metadata={snapshot.metadata} />
      <section className="panel overflow-hidden" aria-labelledby="graph-heading">
        <div className="border-b border-line p-4 sm:p-5">
          <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
            <SectionHeading title="Context-switch evidence graph" description="Enterprise cohort · 7-day window" action={<StatusPill tone="success">Projection verified</StatusPill>} />
            <div className="flex flex-col gap-2 sm:flex-row">
              <label className="relative block"><span className="sr-only">Search evidence</span><Search aria-hidden="true" className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} className="min-h-11 w-full rounded-lg border border-line bg-surface pl-9 pr-3 text-sm sm:w-64" placeholder="Search evidence…" /></label>
              <label className="sr-only" htmlFor="source-filter">Source type</label><select id="source-filter" className="min-h-11 rounded-lg border border-line bg-surface px-3 text-sm font-semibold"><option>All sources</option><option>Telemetry</option><option>Eval result</option><option>Interview</option></select>
            </div>
          </div>
        </div>

        <Tabs.Root defaultValue="graph">
          <div className="flex items-center justify-between border-b border-line px-4 sm:px-5">
            <Tabs.List aria-label="Evidence presentation" className="flex gap-1">
              <Tabs.Trigger value="graph" className="flex min-h-12 items-center gap-2 border-b-2 border-transparent px-3 text-sm font-bold text-muted data-[state=active]:border-brand data-[state=active]:text-brand"><Network aria-hidden="true" size={16} />Graph</Tabs.Trigger>
              <Tabs.Trigger value="list" className="flex min-h-12 items-center gap-2 border-b-2 border-transparent px-3 text-sm font-bold text-muted data-[state=active]:border-brand data-[state=active]:text-brand"><List aria-hidden="true" size={16} />Accessible list</Tabs.Trigger>
            </Tabs.List>
            <p className="hidden text-xs text-muted sm:block">{snapshot.graph.nodes.length} nodes · {snapshot.graph.edges.length} relations</p>
          </div>

          <div className="grid lg:grid-cols-[minmax(0,1fr)_21rem]">
            <div className="min-h-[29rem] p-4 sm:p-6">
              <Tabs.Content value="graph" className="h-full focus:outline-none">
                <h2 id="graph-heading" className="sr-only">Interactive evidence graph</h2>
                <div className="grid h-full min-h-[24rem] grid-cols-2 gap-4 rounded-xl border border-dashed border-line bg-[radial-gradient(circle_at_center,rgb(var(--border))_1px,transparent_1px)] bg-[length:22px_22px] p-4 sm:grid-cols-3 sm:p-8">
                  {visibleNodes.map((node, index) => <button key={node.id} onClick={() => setSelectedId(node.id)} aria-pressed={selected.id === node.id} className={`relative min-h-28 rounded-xl border-2 p-3 text-left shadow-panel transition hover:-translate-y-0.5 ${nodeTone[node.type]} ${selected.id === node.id ? "ring-2 ring-brand ring-offset-2" : ""} ${index === 3 ? "sm:col-start-2" : ""}`}><span className="block text-[0.65rem] font-black uppercase tracking-wider opacity-70">{node.type}</span><span className="mt-2 block text-sm font-extrabold text-ink">{node.label}</span><span className="mt-2 block text-xs font-semibold text-muted">{node.supporting} support · {node.contrary} contrary</span></button>)}
                  {visibleNodes.length === 0 ? <div role="status" className="col-span-full grid place-items-center text-center text-sm text-muted">No evidence matches “{query}”. Clear the search to restore the graph.</div> : null}
                </div>
                <div className="mt-4 flex flex-wrap gap-2" aria-label="Graph relation summary">{snapshot.graph.edges.map((edge) => <span key={edge.id} className="inline-flex items-center gap-2 rounded-full border border-line bg-raised px-3 py-1.5 text-xs font-bold text-muted"><GitBranch aria-hidden="true" size={13} />{edge.relation.replace("_", " ")}</span>)}</div>
              </Tabs.Content>

              <Tabs.Content value="list" className="focus:outline-none">
                <h2 className="sr-only">Accessible evidence list</h2>
                <ul className="space-y-3">{visibleNodes.map((node) => <li key={node.id}><button onClick={() => setSelectedId(node.id)} aria-pressed={selected.id === node.id} className={`w-full rounded-lg border p-4 text-left hover:border-brand/50 ${selected.id === node.id ? "border-brand bg-brand/5" : "border-line bg-surface"}`}><span className="flex flex-wrap items-center justify-between gap-2"><strong>{node.label}</strong><StatusPill tone={node.type === "anomaly" ? "danger" : node.type === "insight" ? "success" : "info"}>{node.type}</StatusPill></span><span className="mt-2 block text-sm leading-6 text-muted">{node.summary}</span></button></li>)}</ul>
                <h3 className="mt-6 text-sm font-extrabold">Relationships</h3>
                <ul className="mt-3 space-y-2">{snapshot.graph.edges.map((edge) => <li key={edge.id} className="flex flex-wrap items-center gap-2 rounded-lg bg-raised p-3 text-xs"><span className="font-semibold">{snapshot.graph.nodes.find((node) => node.id === edge.source)?.label}</span><ArrowRight aria-hidden="true" size={14} /><strong>{edge.relation.replace("_", " ")}</strong><ArrowRight aria-hidden="true" size={14} /><span className="font-semibold">{snapshot.graph.nodes.find((node) => node.id === edge.target)?.label}</span></li>)}</ul>
              </Tabs.Content>
            </div>
            <EvidenceInspector node={selected} />
          </div>
        </Tabs.Root>
        <div className="border-t border-line bg-success/5 px-5 py-3 text-xs font-semibold text-success"><CheckCircle2 aria-hidden="true" className="mr-2 inline" size={15} />All displayed nodes resolve to synthetic source provenance.</div>
      </section>
    </>
  );
}
