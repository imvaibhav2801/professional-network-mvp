import type { Metadata } from "next";

export const metadata: Metadata = { title: "Saved", robots: { index: false, follow: false } };

export default function Layout({ children }: { children: React.ReactNode }) { return children; }
