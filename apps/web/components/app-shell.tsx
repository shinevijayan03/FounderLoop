"use client";

import {
  Activity,
  Boxes,
  CircleDotDashed,
  GitBranch,
  LayoutDashboard,
  Radio,
  Scale,
  ShieldCheck
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as Tooltip from "@radix-ui/react-tooltip";

const navigation = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/evidence", label: "Evidence", icon: GitBranch },
  { href: "/arena/arena-demo-000047", label: "Arena", icon: Boxes },
  { href: "/recorder/SESSION-DEMO-0047", label: "Recorder", icon: Activity },
  { href: "/decisions", label: "Decisions", icon: Scale }
] as const;

function isCurrent(pathname: string, href: string) {
  if (href === "/dashboard") return pathname === href;
  return pathname.startsWith(href.split("/").slice(0, 2).join("/"));
}

export function AppShell({ children }: { readonly children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <Tooltip.Provider delayDuration={250}>
      <div className="min-h-screen lg:grid lg:grid-cols-[15.5rem_minmax(0,1fr)]">
        <aside className="hidden border-r border-line bg-surface/85 px-4 py-5 backdrop-blur lg:fixed lg:inset-y-0 lg:block lg:w-[15.5rem]">
          <Link href="/dashboard" className="flex min-h-11 items-center gap-3 rounded-lg px-2" aria-label="FounderLoop overview">
            <span className="grid size-10 place-items-center rounded-xl bg-ink text-white shadow-panel"><CircleDotDashed aria-hidden="true" size={21} /></span>
            <span><span className="block font-extrabold tracking-tight">FounderLoop</span><span className="text-xs text-muted">Decision workspace</span></span>
          </Link>
          <nav aria-label="Primary navigation" className="mt-9 space-y-1">
            {navigation.map(({ href, label, icon: Icon }) => {
              const current = isCurrent(pathname, href);
              return (
                <Link key={href} href={href} aria-current={current ? "page" : undefined} className={`flex min-h-11 items-center gap-3 rounded-lg px-3 text-sm font-semibold ${current ? "bg-brand/10 text-brand" : "text-muted hover:bg-background hover:text-ink"}`}>
                  <Icon aria-hidden="true" size={18} />{label}
                </Link>
              );
            })}
          </nav>
          <div className="absolute inset-x-4 bottom-5 rounded-card border border-line bg-raised p-3">
            <div className="flex items-center gap-2 text-xs font-bold text-success"><ShieldCheck aria-hidden="true" size={16} />Local-first mode</div>
            <p className="mt-1.5 text-xs leading-5 text-muted">No external action is performed from this review workspace.</p>
          </div>
        </aside>

        <div className="min-w-0 lg:col-start-2">
          <header className="sticky top-0 z-30 border-b border-line bg-surface/90 backdrop-blur-xl">
            <div className="flex min-h-16 items-center justify-between gap-3 px-4 sm:px-6 xl:px-8">
              <Link href="/dashboard" className="flex min-h-11 items-center gap-2 font-extrabold lg:hidden"><CircleDotDashed aria-hidden="true" size={22} />FounderLoop</Link>
              <div className="hidden items-center gap-2 text-sm text-muted lg:flex"><Radio aria-hidden="true" className="text-success" size={16} /><span>Offline review ready</span></div>
              <div className="ml-auto flex items-center gap-2">
                <Tooltip.Root>
                  <Tooltip.Trigger asChild>
                    <button className="button-ghost !min-h-10 !px-2" aria-label="Provider status: deterministic offline provider"><CircleDotDashed aria-hidden="true" size={18} /></button>
                  </Tooltip.Trigger>
                  <Tooltip.Portal><Tooltip.Content sideOffset={8} className="z-50 rounded-md bg-ink px-3 py-2 text-xs font-semibold text-white shadow-panel">Deterministic offline provider<Tooltip.Arrow className="fill-ink" /></Tooltip.Content></Tooltip.Portal>
                </Tooltip.Root>
                <div className="grid size-9 place-items-center rounded-full bg-brand/10 text-sm font-extrabold text-brand" aria-label="Signed in as demo operator">FL</div>
              </div>
            </div>
            <nav aria-label="Mobile navigation" className="scrollbar-thin flex overflow-x-auto border-t border-line px-2 lg:hidden">
              {navigation.map(({ href, label, icon: Icon }) => {
                const current = isCurrent(pathname, href);
                return <Link key={href} href={href} aria-current={current ? "page" : undefined} className={`flex min-h-12 shrink-0 items-center gap-2 border-b-2 px-3 text-xs font-bold ${current ? "border-brand text-brand" : "border-transparent text-muted"}`}><Icon aria-hidden="true" size={16} />{label}</Link>;
              })}
            </nav>
          </header>
          <main id="main-content" tabIndex={-1} className="mx-auto w-full max-w-[100rem] px-4 py-6 sm:px-6 lg:py-8 xl:px-8">{children}</main>
        </div>
      </div>
    </Tooltip.Provider>
  );
}
