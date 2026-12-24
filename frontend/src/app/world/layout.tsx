import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Crosslore",
  description: "Your next connection could change what comes next. Meet people beyond your industry.",
  alternates: { canonical: `${SITE}/world` },
  openGraph: { title: "Crosslore | Crosslore", description: "Your next connection could change what comes next. Meet people beyond your industry.", url: `${SITE}/world`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
