import type { MetadataRoute } from "next";

const siteUrl = "https://crosslore-git-main-heeben.vercel.app";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      { userAgent: "*", allow: "/", disallow: ["/api/", "/login", "/register", "/messages", "/notifications"] },
    ],
    sitemap: `${siteUrl}/sitemap.xml`,
    host: siteUrl,
  };
}
