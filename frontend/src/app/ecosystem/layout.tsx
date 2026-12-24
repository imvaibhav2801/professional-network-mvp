import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Ecosystem",
  description: "Organisations, ideas and opportunities across industries, connected through the people behind them.",
  alternates: { canonical: `${SITE}/ecosystem` },
  openGraph: { title: "Ecosystem | Crosslore", description: "Organisations, ideas and opportunities across industries, connected through the people behind them.", url: `${SITE}/ecosystem`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
