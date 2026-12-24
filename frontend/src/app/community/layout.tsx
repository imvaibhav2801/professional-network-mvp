import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Communities",
  description: "Join communities of people who share your field or goals, and build relationships that move your work forward.",
  alternates: { canonical: `${SITE}/community` },
  openGraph: { title: "Communities | Crosslore", description: "Join communities of people who share your field or goals, and build relationships that move your work forward.", url: `${SITE}/community`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
