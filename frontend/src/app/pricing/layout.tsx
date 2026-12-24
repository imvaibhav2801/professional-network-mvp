import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Pricing",
  description: "Compare Crosslore Free, Premium and Pro plans and pick the tools that fit your goals.",
  alternates: { canonical: `${SITE}/pricing` },
  openGraph: { title: "Pricing | Crosslore", description: "Compare Crosslore Free, Premium and Pro plans and pick the tools that fit your goals.", url: `${SITE}/pricing`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
