import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/api/", "/login", "/register", "/messages", "/notifications"],
    },
    sitemap: "https://crosslore.com/sitemap.xml",
    host: "https://crosslore.com",
  };
}
