import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "News",
  description: "Updates from Crosslore: new features, announcements and platform progress.",
  alternates: { canonical: `${SITE}/news` },
  openGraph: { title: "News | Crosslore", description: "Updates from Crosslore: new features, announcements and platform progress.", url: `${SITE}/news`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
