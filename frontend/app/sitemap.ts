import type { MetadataRoute } from "next";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const SITE_URL = "https://togga.pt";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const entries: MetadataRoute.Sitemap = [
    { url: SITE_URL, lastModified: new Date(), changeFrequency: "daily", priority: 1 },
    { url: `${SITE_URL}/search`, changeFrequency: "daily", priority: 0.9 },
    { url: `${SITE_URL}/pro`, changeFrequency: "monthly", priority: 0.7 },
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

  // Add acordao pages (latest 1000)
  try {
    const res = await fetch(`${API_URL}/search?q=*&per_page=100&sort=date`, { cache: "no-store" });
    if (res.ok) {
      const data: { results: { id: string; data_sessao: string | null }[] } = await res.json();
      for (const r of data.results) {
        entries.push({
          url: `${SITE_URL}/acordao/${r.id}`,
          lastModified: r.data_sessao ? new Date(r.data_sessao) : undefined,
          changeFrequency: "monthly",
          priority: 0.6,
        });
      }
    }
  } catch {
    // API might not be available during build
  }

  return entries;
}
