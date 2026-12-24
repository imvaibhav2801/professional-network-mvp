import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Discover people",
  description: "Find professionals, creators, freelancers and mentors by skill, industry and interest.",
  alternates: { canonical: `${SITE}/discover` },
  openGraph: { title: "Discover people | Crosslore", description: "Find professionals, creators, freelancers and mentors by skill, industry and interest.", url: `${SITE}/discover`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
