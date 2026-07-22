import type { Metadata } from "next";

import { RecorderView } from "@/components/recorder-view";
import { loadFounderLoopSnapshot } from "@/lib/data";

export const metadata: Metadata = { title: "Flight Recorder" };

export default async function RecorderPage() {
  const snapshot = await loadFounderLoopSnapshot();
  return <RecorderView snapshot={snapshot} />;
}
