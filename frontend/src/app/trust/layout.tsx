import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Verification and trust",
  description: "How Crosslore verifies members and keeps the network safe, with a verification centre for your profile.",
  alternates: { canonical: `${SITE}/trust` },
  openGraph: { title: "Verification and trust | Crosslore", description: "How Crosslore verifies members and keeps the network safe, with a verification centre for your profile.", url: `${SITE}/trust`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
