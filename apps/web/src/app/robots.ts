import type { MetadataRoute } from "next";

const siteUrl = "https://kinfold-two.vercel.app";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      // /api/* are proxy routes, not pages. /dashboard is a private,
      // per-signed-in-owner view with nothing to index.
      disallow: ["/api/", "/dashboard", "/auth/callback"],
    },
    sitemap: `${siteUrl}/sitemap.xml`,
  };
}
