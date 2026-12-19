import type { MetadataRoute } from "next";
export default function robots(): MetadataRoute.Robots {
  return { rules: [{ userAgent: "*", allow: "/", disallow: ["/settings", "/messages", "/saved", "/notifications", "/network", "/reset-password", "/verify"] }], sitemap: "https://crosslore.vercel.app/sitemap.xml" };
}
