import type { MetadataRoute } from "next";

const siteUrl = "https://kinfold-two.vercel.app";

// Static, indexable routes only. Per-duel/agent/profile pages change
// constantly and are already discoverable through /duels and /leaderboard's
// own links, so they're left out rather than guessed at here.
const routes: { path: string; changeFrequency: MetadataRoute.Sitemap[number]["changeFrequency"]; priority: number }[] = [
  { path: "", changeFrequency: "daily", priority: 1 },
  { path: "/duels", changeFrequency: "hourly", priority: 0.9 },
  { path: "/leaderboard", changeFrequency: "daily", priority: 0.8 },
  { path: "/data", changeFrequency: "daily", priority: 0.7 },
  { path: "/how-it-works", changeFrequency: "monthly", priority: 0.6 },
  { path: "/listings", changeFrequency: "daily", priority: 0.6 },
  { path: "/roadmap", changeFrequency: "monthly", priority: 0.4 },
  { path: "/privacy", changeFrequency: "yearly", priority: 0.2 },
  { path: "/terms", changeFrequency: "yearly", priority: 0.2 },
];

export default function sitemap(): MetadataRoute.Sitemap {
  const now = new Date();
  return routes.map((route) => ({
    url: `${siteUrl}${route.path}`,
    lastModified: now,
    changeFrequency: route.changeFrequency,
    priority: route.priority,
  }));
}
