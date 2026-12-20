import type { MetadataRoute } from "next";

const baseUrl = "https://crosslore-git-main-heeben.vercel.app";

export default function sitemap(): MetadataRoute.Sitemap {
  const publicRoutes = [
    "",
    "/about",
    "/privacy",
    "/terms",
    "/contact",
    "/connect",
    "/discover",
    "/opportunities",
    "/institutions",
    "/ecosystem",
    "/career",
    "/resume",
  ];

  return publicRoutes.map((route) => ({
    url: `${baseUrl}${route}`,
    changeFrequency: route === "" ? "daily" : "monthly",
    priority: route === "" ? 1 : ["/about", "/privacy", "/terms", "/contact"].includes(route) ? 0.8 : 0.6,
  }));
}
