import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Ask the network",
  description: "Post a question and get answers from professionals across industries, or share what you know to help others.",
  alternates: { canonical: `${SITE}/ask` },
  openGraph: { title: "Ask the network | Crosslore", description: "Post a question and get answers from professionals across industries, or share what you know to help others.", url: `${SITE}/ask`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
