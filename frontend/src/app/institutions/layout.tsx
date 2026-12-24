import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Institutions",
  description: "A connected space for schools, colleges, companies and communities to reach members and collaborate.",
  alternates: { canonical: `${SITE}/institutions` },
  openGraph: { title: "Institutions | Crosslore", description: "A connected space for schools, colleges, companies and communities to reach members and collaborate.", url: `${SITE}/institutions`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
