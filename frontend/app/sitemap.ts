import type { MetadataRoute } from "next";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const SITE_URL = "https://togga.pt";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const entries: MetadataRoute.Sitemap = [
    { url: SITE_URL, lastModified: new Date(), changeFrequency: "daily", priority: 1 },
    { url: `${SITE_URL}/search`, changeFrequency: "daily", priority: 0.9 },
    { url: `${SITE_URL}/tribunais`, changeFrequency: "weekly", priority: 0.8 },
    { url: `${SITE_URL}/estatisticas`, changeFrequency: "daily", priority: 0.7 },
    { url: `${SITE_URL}/pro`, changeFrequency: "monthly", priority: 0.7 },
    { url: `${SITE_URL}/faqs`, changeFrequency: "monthly", priority: 0.6 },
    { url: `${SITE_URL}/termos`, changeFrequency: "yearly", priority: 0.3 },
    { url: `${SITE_URL}/privacidade`, changeFrequency: "yearly", priority: 0.3 },
    { url: `${SITE_URL}/cookies`, changeFrequency: "yearly", priority: 0.3 },
  ];

  // Add tribunal pages
  try {
    const res = await fetch(`${API_URL}/tribunais`, { cache: "no-store" });
    if (res.ok) {
      const tribunais: { codigo: string }[] = await res.json();
      for (const t of tribunais) {
        entries.push({
          url: `${SITE_URL}/tribunal/${t.codigo.toLowerCase()}`,
          changeFrequency: "weekly",
          priority: 0.8,
        });
      }
    }
  } catch {
    // API might not be available during build
  }

  return entries;
}
