import type { Metadata } from "next";

import { DecisionsView } from "@/components/decisions-view";
import { loadFounderLoopSnapshot } from "@/lib/data";

export const metadata: Metadata = { title: "Decision Ledger" };

export default async function DecisionsPage() {
  const snapshot = await loadFounderLoopSnapshot();
  return <DecisionsView snapshot={snapshot} />;
}
