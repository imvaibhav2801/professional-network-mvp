import type { MetadataRoute } from "next";

const baseUrl = "https://crosslore.vercel.app";

export default function sitemap(): MetadataRoute.Sitemap {
  const publicRoutes = [
    "",
    "/about",
    "/insights",
    "/insights/build-a-professional-portfolio-as-a-student",
    "/insights/find-cross-disciplinary-collaborators",
    "/insights/make-a-freelance-profile-useful-to-clients",
    "/insights/turn-online-networking-into-real-conversations",
    "/insights/evaluate-online-opportunities-and-competitions",
    "/privacy",
    "/terms",
    "/contact",
    "/guidelines",
    "/help",
    "/trust",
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
