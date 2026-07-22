"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { CheckCircle2, FileArchive, Filter, Hash, LockKeyhole, Scale, ShieldCheck, X } from "lucide-react";
import { useMemo, useState } from "react";

import { DataOriginBanner, PageHeading, SectionHeading, StatusPill } from "@/components/shared";
import type { Decision, FounderLoopSnapshot } from "@/lib/contracts";

function DecisionDrawer({ decision }: { readonly decision: Decision }) {
  return (
    <Dialog.Root>
      <Dialog.Trigger asChild><button className="button-secondary">View detail<span className="sr-only"> for {decision.id}</span></button></Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-ink/45 backdrop-blur-sm" />
        <Dialog.Content className="fixed inset-y-0 right-0 z-50 w-full max-w-xl overflow-y-auto border-l border-line bg-surface p-5 shadow-2xl sm:p-7">
          <div className="flex items-start justify-between gap-3"><div><p className="eyebrow">Immutable decision</p><Dialog.Title className="metric-number mt-2 text-2xl font-black">{decision.id}</Dialog.Title><Dialog.Description className="mt-2 text-sm text-muted">Recorded {decision.createdAt.replace("T", " · ").replace("Z", " UTC")}</Dialog.Description></div><Dialog.Close className="button-ghost !size-11 !p-0" aria-label="Close decision detail"><X aria-hidden="true" size={20} /></Dialog.Close></div>
          <div className="mt-6 grid grid-cols-2 gap-3"><div className="rounded-lg border border-line bg-raised p-4"><p className="text-xs font-bold text-muted">Verdict</p><div className="mt-2"><StatusPill tone={decision.verdict === "ITERATE" ? "warning" : decision.verdict === "SHIP" ? "success" : "danger"}>{decision.verdict}</StatusPill></div></div><div className="rounded-lg border border-line bg-raised p-4"><p className="text-xs font-bold text-muted">Selected variant</p><p className="metric-number mt-2 text-2xl font-black">{decision.selectedVariant}</p></div></div>
          <dl className="mt-6 divide-y divide-line rounded-card border border-line">
            <div className="p-4"><dt className="text-xs font-extrabold uppercase tracking-wide text-muted">Rationale</dt><dd className="mt-2 text-sm leading-6">{decision.rationale}</dd></div>
            <div className="p-4"><dt className="text-xs font-extrabold uppercase tracking-wide text-muted">Evidence</dt><dd className="mt-2 text-sm leading-6">{decision.evidence}</dd></div>
            <div className="p-4"><dt className="text-xs font-extrabold uppercase tracking-wide text-muted">Guardrails</dt><dd className="mt-2 text-sm leading-6">{decision.guardrails}</dd></div>
            <div className="p-4"><dt className="text-xs font-extrabold uppercase tracking-wide text-muted">Execution package</dt><dd className="mt-2 flex items-center gap-2 text-sm font-bold"><FileArchive aria-hidden="true" className="text-info" size={16} />{decision.packageStatus}</dd></div>
          </dl>
          <section aria-labelledby="hash-heading" className="mt-6 rounded-card bg-ink p-4 text-white"><div className="flex items-center justify-between gap-3"><h2 id="hash-heading" className="flex items-center gap-2 text-sm font-extrabold"><Hash aria-hidden="true" size={16} />Hash chain</h2><span className="flex items-center gap-1.5 text-xs font-bold text-emerald-300"><CheckCircle2 aria-hidden="true" size={14} />{decision.chainStatus}</span></div><dl className="mt-4 space-y-3 font-mono text-xs text-slate-300"><div><dt>Previous hash</dt><dd className="mt-1 text-white">{decision.previousHash}</dd></div><div><dt>Record hash</dt><dd className="mt-1 text-white">{decision.recordHash}</dd></div></dl></section>
          <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-end"><button className="button-secondary"><FileArchive aria-hidden="true" size={16} />Inspect local package</button><Dialog.Close className="button-primary">Done</Dialog.Close></div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function DecisionsView({ snapshot }: { readonly snapshot: FounderLoopSnapshot }) {
  const [verdict, setVerdict] = useState("ALL");
  const filtered = useMemo(() => snapshot.decisions.filter((decision) => verdict === "ALL" || decision.verdict === verdict), [snapshot.decisions, verdict]);
  const integrityOkay = snapshot.decisions.every((decision) => decision.chainStatus === "verified");
  return (
    <>
      <PageHeading eyebrow="Decision Ledger" title="Review the chain, not just the conclusion." description="Verdict, selected variant, evidence, and bounded execution scope remain distinct and auditable." />
      <DataOriginBanner metadata={snapshot.metadata} />
      <div role={integrityOkay ? "status" : "alert"} className={`mb-4 flex flex-col gap-3 rounded-card border p-4 sm:flex-row sm:items-center ${integrityOkay ? "border-success/25 bg-success/5" : "border-danger/25 bg-danger/5"}`}><span className={`grid size-9 shrink-0 place-items-center rounded-lg ${integrityOkay ? "bg-success/10 text-success" : "bg-danger/10 text-danger"}`}><ShieldCheck aria-hidden="true" size={19} /></span><div><p className="text-sm font-extrabold">{integrityOkay ? "Ledger chain verified" : "Ledger integrity failure"}</p><p className="mt-1 text-xs text-muted">{integrityOkay ? "Every record hash links to its predecessor. Writes remain approval-gated." : "Decision writes are disabled. Existing records remain readable."}</p></div><StatusPill tone={integrityOkay ? "success" : "danger"}>{snapshot.decisions.length} records checked</StatusPill></div>

      <section className="panel overflow-hidden" aria-labelledby="ledger-heading">
        <div className="flex flex-col gap-4 border-b border-line p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6"><SectionHeading title="Immutable records" description="Newest decision first" /><label className="flex items-center gap-2 text-sm font-bold text-muted"><Filter aria-hidden="true" size={16} />Verdict<span className="sr-only"> filter</span><select value={verdict} onChange={(event) => setVerdict(event.target.value)} className="min-h-11 rounded-lg border border-line bg-surface px-3 text-sm text-ink"><option value="ALL">All</option><option value="SHIP">SHIP</option><option value="ITERATE">ITERATE</option><option value="KILL">KILL</option></select></label></div>
        <div className="scrollbar-thin overflow-x-auto">
          <table className="w-full min-w-[48rem] border-collapse text-left">
            <caption className="sr-only">FounderLoop immutable decision ledger</caption>
            <thead className="bg-raised text-[0.68rem] uppercase tracking-wider text-muted"><tr><th scope="col" className="px-5 py-3 font-extrabold">Decision</th><th scope="col" className="px-5 py-3 font-extrabold">Verdict</th><th scope="col" className="px-5 py-3 font-extrabold">Selected variant</th><th scope="col" className="px-5 py-3 font-extrabold">Chain</th><th scope="col" className="px-5 py-3 font-extrabold">Recorded</th><th scope="col" className="px-5 py-3"><span className="sr-only">Actions</span></th></tr></thead>
            <tbody className="divide-y divide-line">{filtered.map((decision) => <tr key={decision.id} className="hover:bg-brand/[0.025]"><th scope="row" className="metric-number px-5 py-4 text-sm font-extrabold">{decision.id}</th><td className="px-5 py-4"><StatusPill tone={decision.verdict === "ITERATE" ? "warning" : decision.verdict === "SHIP" ? "success" : "danger"}>{decision.verdict}</StatusPill></td><td className="px-5 py-4"><span className="inline-grid size-8 place-items-center rounded-lg bg-brand/10 text-sm font-black text-brand">{decision.selectedVariant}</span></td><td className="px-5 py-4"><span className="flex items-center gap-2 text-xs font-bold text-success"><LockKeyhole aria-hidden="true" size={14} />{decision.chainStatus}</span></td><td className="metric-number px-5 py-4 text-xs font-semibold text-muted">{decision.createdAt.slice(0, 10)}</td><td className="px-5 py-4 text-right"><DecisionDrawer decision={decision} /></td></tr>)}</tbody>
          </table>
          {filtered.length === 0 ? <div role="status" className="p-10 text-center text-sm text-muted">No decisions match this verdict filter.</div> : null}
        </div>
        <div className="flex items-center gap-2 border-t border-line bg-raised px-5 py-3 text-xs text-muted"><Scale aria-hidden="true" size={15} /><span>Verdicts and selected variants are intentionally separate fields.</span><span className="ml-auto hidden items-center gap-1.5 font-semibold text-success sm:flex"><CheckCircle2 aria-hidden="true" size={14} />Read-only review mode</span></div>
      </section>
    </>
  );
}
