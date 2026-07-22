import { AlertTriangle, CheckCircle2, Database, Info, TriangleAlert } from "lucide-react";

import type { DataMetadata, Tone } from "@/lib/contracts";

const toneStyles: Record<Tone, string> = {
  success: "border-success/25 bg-success/10 text-success",
  warning: "border-warning/25 bg-warning/10 text-warning",
  danger: "border-danger/25 bg-danger/10 text-danger",
  info: "border-info/25 bg-info/10 text-info",
  neutral: "border-line bg-background text-muted"
};

export function StatusPill({ tone, children }: { readonly tone: Tone; readonly children: React.ReactNode }) {
  return <span className={`inline-flex min-h-7 items-center gap-1.5 rounded-full border px-2.5 text-xs font-extrabold ${toneStyles[tone]}`}>{tone === "success" ? <CheckCircle2 aria-hidden="true" size={13} /> : tone === "danger" ? <TriangleAlert aria-hidden="true" size={13} /> : null}{children}</span>;
}

export function DataOriginBanner({ metadata }: { readonly metadata: DataMetadata }) {
  const isFixture = metadata.source === "deterministic_fixture";
  return (
    <section aria-label="Data provenance" className={`mb-6 flex flex-col gap-3 rounded-card border p-3.5 sm:flex-row sm:items-center sm:justify-between ${isFixture ? "border-warning/25 bg-warning/5" : "border-success/25 bg-success/5"}`}>
      <div className="flex min-w-0 items-start gap-3">
        <span className={`mt-0.5 grid size-8 shrink-0 place-items-center rounded-lg ${isFixture ? "bg-warning/10 text-warning" : "bg-success/10 text-success"}`}><Database aria-hidden="true" size={17} /></span>
        <div><p className="text-xs font-extrabold tracking-wide">{metadata.label}</p><p className="mt-0.5 text-xs text-muted">{metadata.provider} · template {metadata.templateVersion}</p></div>
      </div>
      <div className="flex items-center gap-2 text-xs text-muted"><Info aria-hidden="true" size={14} />{metadata.watermark}</div>
      {metadata.fallbackReason ? <p role="status" className="basis-full text-xs font-semibold text-warning sm:basis-auto"><AlertTriangle aria-hidden="true" className="mr-1 inline" size={14} />{metadata.fallbackReason}</p> : null}
    </section>
  );
}

export function PageHeading({ eyebrow, title, description, actions }: { readonly eyebrow: string; readonly title: string; readonly description: string; readonly actions?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
      <div className="max-w-3xl"><p className="eyebrow">{eyebrow}</p><h1 className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-muted sm:text-base">{description}</p></div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </div>
  );
}

export function SectionHeading({ title, description, action }: { readonly title: string; readonly description?: string; readonly action?: React.ReactNode }) {
  return <div className="flex items-start justify-between gap-3"><div><h2 className="text-base font-extrabold tracking-tight sm:text-lg">{title}</h2>{description ? <p className="mt-1 text-sm text-muted">{description}</p> : null}</div>{action}</div>;
}
