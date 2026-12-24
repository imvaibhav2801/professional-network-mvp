import type { Metadata } from "next";
import { SITE } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Hire a professional",
  description: "Post what you need done and hear from skilled freelancers and service providers, or browse open requests and offer your skills.",
  alternates: { canonical: `${SITE}/gigs` },
  openGraph: { title: "Hire a professional | Crosslore", description: "Post what you need done and hear from skilled freelancers and service providers, or browse open requests and offer your skills.", url: `${SITE}/gigs`, siteName: "Crosslore", type: "website" },
};

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
