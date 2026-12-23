import type { MetadataRoute } from "next";
import { insights } from "./insights/content";

const baseUrl = (process.env.NEXT_PUBLIC_SITE_URL || "https://crosslore.vercel.app").replace(/\/$/, "");

export const revalidate = 3600;
const API = (process.env.NEXT_PUBLIC_API_URL || "https://professional-network-mvp.onrender.com").replace(/\/$/, "");

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const coreRoutes = ["", "/about", "/contact", "/privacy", "/terms", "/guidelines", "/help", "/insights", "/connect", "/opportunities", "/ecosystem", "/institutions", "/career", "/agencies", "/investors", "/pricing", "/news"];
  const core = coreRoutes.map((route) => ({
    url: baseUrl + route,
    changeFrequency: (route === "" ? "weekly" : "monthly") as "weekly" | "monthly",
    priority: route === "" ? 1 : ["/about", "/contact", "/privacy", "/terms", "/insights"].includes(route) ? 0.8 : 0.65,
  }));
  const articles = insights.map((item) => ({
    url: baseUrl + "/insights/" + item.slug,
    changeFrequency: "monthly" as const,
    priority: 0.7,
  }));
  let profiles: MetadataRoute.Sitemap = [];
  try {
    const r = await fetch(`${API}/api/v1/public/profiles`, { next: { revalidate: 3600 } });
    if (r.ok) profiles = ((await r.json()) as { id: number }[]).map((p) => ({ url: `${baseUrl}/profile/${p.id}`, changeFrequency: "weekly" as const, priority: 0.5 }));
  } catch { /* the sitemap still works without profiles */ }
  return [...core, ...articles, ...profiles];
}
