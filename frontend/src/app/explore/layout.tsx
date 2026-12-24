import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Explore",
  description: "One search across people, groups, projects and opportunities in the Crosslore ecosystem.",
  alternates: { canonical: `${SITE}/explore` },
  openGraph: { title: "Explore | Crosslore", description: "One search across people, groups, projects and opportunities in the Crosslore ecosystem.", url: `${SITE}/explore`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
