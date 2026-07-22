export default function Loading() {
  return <div role="status" aria-live="polite" className="space-y-4"><span className="sr-only">Loading FounderLoop data</span><div className="h-8 w-64 animate-pulse rounded bg-line/60" /><div className="grid gap-4 md:grid-cols-3">{[1, 2, 3].map((item) => <div key={item} className="h-40 animate-pulse rounded-card border border-line bg-surface" />)}</div></div>;
}
