import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Career and opportunities",
  description: "Jobs, mentors, courses and career tools in one place, for people at every stage of work.",
  alternates: { canonical: `${SITE}/career` },
  openGraph: { title: "Career and opportunities | Crosslore", description: "Jobs, mentors, courses and career tools in one place, for people at every stage of work.", url: `${SITE}/career`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
