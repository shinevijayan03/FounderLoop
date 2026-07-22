import type { Metadata } from "next";
import { Inter } from "next/font/google";

import { AppShell } from "@/components/app-shell";
import "@/app/globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: { default: "FounderLoop", template: "%s · FounderLoop" },
  description: "Evidence-bound product decision workspace"
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body className={inter.className}><a className="skip-link" href="#main-content">Skip to main content</a><AppShell>{children}</AppShell></body></html>;
}
