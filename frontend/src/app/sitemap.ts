import type { MetadataRoute } from "next";
export default function sitemap(): MetadataRoute.Sitemap {
  const base = "https://crosslore.vercel.app";
  return ["", "/about", "/discover", "/opportunities", "/guidelines", "/privacy", "/help", "/login"].map((p) => ({ url: base + p }));
}
