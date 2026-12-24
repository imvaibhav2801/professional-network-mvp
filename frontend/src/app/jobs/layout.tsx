import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Jobs",
  description: "Browse open roles posted by companies and professionals, and apply with your Crosslore profile.",
  alternates: { canonical: `${SITE}/jobs` },
  openGraph: { title: "Jobs | Crosslore", description: "Browse open roles posted by companies and professionals, and apply with your Crosslore profile.", url: `${SITE}/jobs`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
