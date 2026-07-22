import type { Metadata } from "next";

import { ArenaView } from "@/components/arena-view";
import { loadFounderLoopSnapshot } from "@/lib/data";

export const metadata: Metadata = { title: "Prototype Arena" };

export default async function ArenaPage() {
  const snapshot = await loadFounderLoopSnapshot();
  return <ArenaView snapshot={snapshot} />;
}
