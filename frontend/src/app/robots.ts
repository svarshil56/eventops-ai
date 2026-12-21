import type { MetadataRoute } from "next";
import { isIndexable, siteOrigin } from "@/lib/site";

export default function robots(): MetadataRoute.Robots {
  if (!isIndexable || !siteOrigin) return { rules: { userAgent: "*", disallow: "/" } };
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/overview", "/chat", "/knowledge", "/intelligence", "/alerts", "/status", "/sign-in", "/sign-up", "/api/"],
    },
    sitemap: `${siteOrigin}/sitemap.xml`,
  };
}
