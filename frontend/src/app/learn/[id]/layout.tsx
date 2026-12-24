import type { Metadata } from "next";
import { API_BASE, SITE, ldJson } from "@/lib/seo";

type Course = { id: number; title: string; summary: string; provider_name: string; category: string; level: string; format: string; price: number | string; currency: string; duration: string; language: string; image_url: string; tags: string[] };

async function load(id: string): Promise<Course | null> {
  if (!/^\d+$/.test(id)) return null;
  try {
    const r = await fetch(`${API_BASE}/api/v1/learn/course/${id}`, { next: { revalidate: 1800 } });
    return r.ok ? ((await r.json()) as Course) : null;
  } catch { return null; }
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const c = await load(id);
  if (!c) return { title: "Course", robots: { index: false, follow: true } };
  const title = `${c.title} by ${c.provider_name}`;
  const description = (c.summary || `${c.title}, a ${c.level || "self-paced"} course from ${c.provider_name}.`).replace(/\s+/g, " ").slice(0, 158);
  const images = /^https?:\/\//.test(c.image_url || "") ? [c.image_url] : undefined;
  return { title, description, alternates: { canonical: `${SITE}/learn/${id}` },
    openGraph: { title, description, url: `${SITE}/learn/${id}`, type: "website", siteName: "Crosslore", images }, twitter: { card: images ? "summary_large_image" : "summary", title, description } };
}

export default async function CourseLayout({ children, params }: { children: React.ReactNode; params: Promise<{ id: string }> }) {
  const { id } = await params;
  const c = await load(id);
  const price = Number(c?.price);
  const ld = c ? {
    "@context": "https://schema.org", "@type": "Course", name: c.title, description: c.summary || c.title, url: `${SITE}/learn/${id}`,
    provider: { "@type": "Organization", name: c.provider_name },
    ...(c.language ? { inLanguage: c.language } : {}),
    ...(c.category ? { about: c.category } : {}),
    ...(Number.isFinite(price) ? { offers: { "@type": "Offer", price: price, priceCurrency: c.currency || "INR", category: price === 0 ? "Free" : "Paid" } } : {}),
  } : null;
  return <>{ld && <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: ldJson(ld) }} />}{children}</>;
}
