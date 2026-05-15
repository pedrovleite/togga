export type TocItem = { id: string; text: string };

const HEADING_RE = /<h3\s+id="([^"]+)"[^>]*>([\s\S]*?)<\/h3>/g;

function decodeEntities(s: string): string {
  return s
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}

/**
 * Pull `<h3 id="…">…</h3>` anchors out of HTML produced by
 * `formatJuridicalText`. Pure string parsing — no DOM required.
 */
export function extractTocItems(html: string): TocItem[] {
  if (!html) return [];
  const items: TocItem[] = [];
  HEADING_RE.lastIndex = 0;
  let m: RegExpExecArray | null;
  while ((m = HEADING_RE.exec(html)) !== null) {
    items.push({ id: m[1], text: decodeEntities(m[2]).trim() });
  }
  return items;
}
