import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Stories",
  description: "Progress worth sharing: members post what they are building, learning and achieving.",
  alternates: { canonical: `${SITE}/stories` },
  openGraph: { title: "Stories | Crosslore", description: "Progress worth sharing: members post what they are building, learning and achieving.", url: `${SITE}/stories`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
