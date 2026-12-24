import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Crosslore Connect",
  description: "Describe who you need in plain words and Crosslore Connect finds the right people for you.",
  alternates: { canonical: `${SITE}/connect` },
  openGraph: { title: "Crosslore Connect | Crosslore", description: "Describe who you need in plain words and Crosslore Connect finds the right people for you.", url: `${SITE}/connect`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
