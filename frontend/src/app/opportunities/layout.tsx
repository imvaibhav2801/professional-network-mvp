import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Opportunities",
  description: "Internships, fellowships, events, grants and projects you can apply to, collected in one place.",
  alternates: { canonical: `${SITE}/opportunities` },
  openGraph: { title: "Opportunities | Crosslore", description: "Internships, fellowships, events, grants and projects you can apply to, collected in one place.", url: `${SITE}/opportunities`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
