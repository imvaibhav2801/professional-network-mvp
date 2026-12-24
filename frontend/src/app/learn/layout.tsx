import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Learn",
  description: "Courses from independent instructors, academies and institutions, with communities to learn alongside.",
  alternates: { canonical: `${SITE}/learn` },
  openGraph: { title: "Learn | Crosslore", description: "Courses from independent instructors, academies and institutions, with communities to learn alongside.", url: `${SITE}/learn`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
