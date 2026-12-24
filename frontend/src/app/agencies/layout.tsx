import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Agencies",
  description: "Agencies that turn ideas into outcomes. Find and work with creative, technical and consulting teams.",
  alternates: { canonical: `${SITE}/agencies` },
  openGraph: { title: "Agencies | Crosslore", description: "Agencies that turn ideas into outcomes. Find and work with creative, technical and consulting teams.", url: `${SITE}/agencies`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
