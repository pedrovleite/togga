/**
 * Mapping from tribunal sigla → route slug used by `/tribunal/[codigo]`.
 *
 * Replaces ad-hoc `tribunal.toLowerCase()` calls. An explicit map guards
 * against new siglas with unexpected casing/whitespace and gives a single
 * place to update when the route schema changes.
 */
export const TRIBUNAL_SLUGS: Record<string, string> = {
  STJ: "stj",
  STA: "sta",
  TC: "tc",
  TCON: "tcon",
  TRL: "trl",
  TRP: "trp",
  TRC: "trc",
  TRG: "trg",
  TRE: "tre",
  TCAS: "tcas",
  TCAN: "tcan",
};

/**
 * Resolve a sigla → `/tribunal/<slug>` href. Falls back to a search filter
 * when the sigla isn't a known tribunal — avoids 404s for new tribunais.
 */
export function tribunalHref(sigla: string): string {
  const key = (sigla ?? "").trim().toUpperCase();
  const slug = TRIBUNAL_SLUGS[key];
  if (slug) return `/tribunal/${slug}`;
  return `/search?tribunal=${encodeURIComponent(key)}`;
}
