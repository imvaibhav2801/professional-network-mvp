import type { MetadataRoute } from "next";
import { insights } from "./insights/content";

const baseUrl = "https://crosslore.vercel.app";

export default function sitemap(): MetadataRoute.Sitemap {
  const coreRoutes = ["", "/about", "/contact", "/privacy", "/terms", "/guidelines", "/help", "/insights", "/connect", "/opportunities", "/ecosystem", "/institutions", "/career", "/agencies"];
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
  return [...core, ...articles];
}
