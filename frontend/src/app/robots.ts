import type { MetadataRoute } from "next";

const siteUrl = "https://crosslore.vercel.app";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{
      userAgent: "*",
      allow: ["/", "/about", "/contact", "/privacy", "/terms", "/guidelines", "/help", "/insights/"],
      disallow: ["/api/", "/login", "/register", "/signup", "/forgot-password", "/reset-password", "/verify", "/messages", "/notifications", "/settings", "/profile/edit", "/onboarding", "/saved", "/who-viewed-me", "/analytics", "/progress", "/resume", "/meetings"],
    }],
    sitemap: siteUrl + "/sitemap.xml",
    host: siteUrl,
  };
}
