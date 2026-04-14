import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/auth/", "/pro/sucesso", "/pro/cancelado"],
    },
    sitemap: "https://togga.pt/sitemap.xml",
  };
}
