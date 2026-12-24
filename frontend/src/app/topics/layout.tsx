import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Topics",
  description: "Follow the topics you want to grow in and see people and posts about them.",
  alternates: { canonical: `${SITE}/topics` },
  openGraph: { title: "Topics | Crosslore", description: "Follow the topics you want to grow in and see people and posts about them.", url: `${SITE}/topics`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
