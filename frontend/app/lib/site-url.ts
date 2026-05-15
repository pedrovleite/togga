/**
 * Canonical site URL — used for absolute URLs in metadata, JSON-LD,
 * OpenGraph, sitemap, etc.
 *
 * Reads `NEXT_PUBLIC_SITE_URL` (so the same code works in dev and prod
 * without rebuild) with a hardcoded fallback to the canonical domain.
 */
export const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "") ?? "https://togga.pt";

/**
 * Make `path` (e.g. `/acordao/123`) absolute against SITE_URL.
 * If `path` is already absolute, it's returned unchanged.
 */
export function absoluteUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  if (!path.startsWith("/")) return `${SITE_URL}/${path}`;
  return `${SITE_URL}${path}`;
}

/**
 * Strip simple HTML tags and collapse whitespace; truncate to `max - 1`
 * chars and append `…` if the result would otherwise be longer than `max`.
 * Use for meta `description` (≤ 160 chars by convention).
 */
export function truncateForMeta(text: string | null | undefined, max = 160): string {
  if (!text) return "";
  const stripped = text.replace(/<[^>]*>/g, "").replace(/\s+/g, " ").trim();
  if (stripped.length <= max) return stripped;
  return stripped.slice(0, max - 1).trimEnd() + "…";
}
