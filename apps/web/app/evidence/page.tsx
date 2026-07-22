import type { Metadata } from "next";

import { EvidenceView } from "@/components/evidence-view";
import { loadFounderLoopSnapshot } from "@/lib/data";

export const metadata: Metadata = { title: "Evidence Graph" };

export default async function EvidencePage() {
  const snapshot = await loadFounderLoopSnapshot();
  return <EvidenceView snapshot={snapshot} />;
}
