import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Hub",
  description: "Discover, collaborate and build with people and projects across the network.",
  alternates: { canonical: `${SITE}/hub` },
  openGraph: { title: "Hub | Crosslore", description: "Discover, collaborate and build with people and projects across the network.", url: `${SITE}/hub`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
