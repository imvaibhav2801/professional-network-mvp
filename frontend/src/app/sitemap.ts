import type { MetadataRoute } from "next";

const baseUrl = "https://crosslore-git-main-heeben.vercel.app";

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
    priority: route === "" ? 1 : route === "/about" ? 0.9 : 0.7,
  }));
}
