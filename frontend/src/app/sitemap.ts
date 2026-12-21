import type { MetadataRoute } from "next";
import { isIndexable, siteOrigin } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return isIndexable && siteOrigin ? [{ url: `${siteOrigin}/` }] : [];
}
