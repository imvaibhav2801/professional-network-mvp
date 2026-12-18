import type { MetadataRoute } from "next";

const baseUrl = "https://crosslore.com";

export default function sitemap(): MetadataRoute.Sitemap {
  const publicRoutes = [
    "",
    "/about",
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
    changeFrequency: route === "" ? "daily" : "weekly",
    priority: route === "" ? 1 : 0.7,
  }));
}
