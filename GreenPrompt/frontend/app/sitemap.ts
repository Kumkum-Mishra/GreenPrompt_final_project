import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/site";
import { registry } from "@/lib/registry";

export default function sitemap(): MetadataRoute.Sitemap {
  const lastModified = new Date(registry.meta.generated);
  return ["", "/optimizer", "/models", "/mathematics", "/datasets", "/research"].map((p) => ({ url: `${SITE_URL}${p}`, lastModified }));
}
