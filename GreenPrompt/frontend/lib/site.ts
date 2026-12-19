/** Public origin of the site, used for absolute URLs (sitemap, social previews). */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(/\/+$/, "");
