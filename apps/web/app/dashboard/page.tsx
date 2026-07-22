import type { Metadata } from "next";

import { DashboardView } from "@/components/dashboard-view";
import { loadFounderLoopSnapshot } from "@/lib/data";

export const metadata: Metadata = { title: "Overview" };

export default async function DashboardPage() {
  const snapshot = await loadFounderLoopSnapshot();
  return <DashboardView snapshot={snapshot} />;
}
