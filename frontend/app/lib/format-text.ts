/**
 * Format raw DGSI text (sumário or texto integral) into clean HTML.
 *
 * The DGSI HTML parser (BeautifulSoup get_text) produces fragmented lines:
 *   "3\n.\nDas custas"  → should be "3. Das custas"
 *   "ex\nvi\ndo artigo" → should be "ex vi do artigo"
 *
 * Some tribunals (notably TC) also emit text with single newlines for
 * line-wrapping inside paragraphs AND zero blank lines between paragraphs.
 * For those, we infer paragraph breaks from structural cues.
 */

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

/**
 * URL-safe slug for `<h3 id="...">` anchors. NFD-strips diacritics,
 * lowercases, collapses non-alphanumerics to `-`, caps to 60 chars and
 * prefixes with `s-` so the id never starts with a digit (matches CSS
 * selector rules and stays away from existing id="heading-…" anchors).
 */
function slugifyHeading(text: string): string {
  const base = text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60);
  return base ? `s-${base}` : "s-h";
}

const ROMAN = /^(X{0,3})(IX|IV|V?I{0,3})$/;
const ROMAN_PREFIX = /^([IVXLC]+)\s*[.)\-–—]/;
const NUM_PREFIX = /^(\d{1,2})\s*[.)\-–—]/;
const ALPHA_LIST_PREFIX = /^[a-z]{1,3}\s*[.)\-–—](?:\s|$)/i;
const ANCHOR_WORDS = /^(Acordam|Acordaram|Acordou|Pelo\s+exposto|Nestes\s+termos|Em\s+conclus[ãa]o|Considerando|Em\s+resumo|Dispositivo|Decis[ãa]o)\b/i;

function isRomanNumeral(s: string): boolean {
  const t = s.trim().toUpperCase();
  return t.length > 0 && ROMAN.test(t);
}

/**
 * Stitch fragmented lines back into proper sentences.
 *
 * Rules:
 * 1. A line that is just punctuation (".", ",", ";", ":") → append to previous line
 * 2. A line that is just a number (with optional trailing "." or ")") → join with next line(s)
 * 3. A line ending mid-word and followed by a lowercase line → continuation
 */
function stitchLines(text: string): string {
  const lines = text.split("\n");
  const result: string[] = [];

  let i = 0;
  while (i < lines.length) {
    const line = lines[i].trimEnd();
    const nextLine = i + 1 < lines.length ? lines[i + 1].trimEnd() : "";

    if (line.trim() === "") {
      result.push("");
      i++;
      continue;
    }

    // Line is just punctuation → append to previous non-empty result
    if (/^[.,;:)]+$/.test(line.trim())) {
      if (result.length > 0) {
        const lastIdx = result.length - 1;
        result[lastIdx] = result[lastIdx] + line.trim();
      }
      i++;
      continue;
    }

    // Line is just a Roman marker — possibly followed by a separator on the next line
    // ("I" then "-" then " Title"), or already including the separator ("I.", "II -")
    const romanWithSep = line.trim().match(/^([IVXLC]+)\s*[.)\-–—]$/);
    const romanOnly = line.trim().match(/^([IVXLC]+)$/);
    let romanCombined: string | null = null;
    let romanJ = i + 1;
    if (romanWithSep && isRomanNumeral(romanWithSep[1])) {
      romanCombined = line.trim();
    } else if (
      romanOnly &&
      isRomanNumeral(romanOnly[1]) &&
      romanJ < lines.length &&
      /^[.\-–—)]+$/.test(lines[romanJ].trim())
    ) {
      romanCombined = line.trim() + " " + lines[romanJ].trim();
      romanJ++;
    }
    if (romanCombined !== null) {
      while (romanJ < lines.length && lines[romanJ].trim() === "") romanJ++;
      if (romanJ < lines.length && lines[romanJ].trim().length > 0) {
        romanCombined += " " + lines[romanJ].trim();
        result.push(romanCombined.replace(/\s+/g, " "));
        i = romanJ + 1;
        continue;
      }
      result.push(romanCombined.replace(/\s+/g, " "));
      i++;
      continue;
    }

    // Line is just a digit marker: "1", "1.", "1)" — likely an orphaned list marker
    if (/^\d{1,3}[.)]?$/.test(line.trim())) {
      let combined = line.trim();
      // ensure trailing dot
      if (!/[.)]/.test(combined)) combined += ".";
      let j = i + 1;

      // Consume following punctuation-only lines
      while (j < lines.length && /^[.,;:)]+$/.test(lines[j].trim())) {
        j++;
      }
      // Consume following empty lines (preserve up to one blank for para break)
      while (j < lines.length && lines[j].trim() === "") {
        j++;
      }

      if (j < lines.length && lines[j].trim().length > 0) {
        combined += " " + lines[j].trim();
        result.push(combined);
        i = j + 1;
        continue;
      }
      i++;
      continue;
    }

    // Orphan markers + identification labels:
    // - Degree marker: "5.ª.", "45.º"
    // - Standalone uppercase letter: "J.", "A."
    // - Identification label: "27. BB:" (numbered + uppercase short label + colon)
    // Glue with next non-blank content line; drop the marker if no content follows.
    if (/^(?:\d+\.[ºª]\.?|[A-Z]\.|\d{1,3}\.\s+[A-Z]+:)$/.test(line.trim())) {
      const marker = line.trim();
      let j = i + 1;
      while (j < lines.length && lines[j].trim() === "") j++;
      if (j < lines.length && lines[j].trim().length > 0) {
        result.push(marker + " " + lines[j].trim());
        i = j + 1;
        continue;
      }
      // No follow-up — skip the orphan marker silently.
      i++;
      continue;
    }

    // Next line starts with lowercase → continuation (unless it's a list marker like "a)", "aa)")
    if (
      nextLine.trim().length > 0 &&
      /^[a-záàâãéèêíïóôõúüç]/.test(nextLine.trim()) &&
      !ALPHA_LIST_PREFIX.test(nextLine.trim())
    ) {
      let combined = line.trimEnd() + " " + nextLine.trim();
      let j = i + 2;
      while (
        j < lines.length &&
        lines[j].trim().length > 0 &&
        /^[a-záàâãéèêíïóôõúüç]/.test(lines[j].trim()) &&
        !ALPHA_LIST_PREFIX.test(lines[j].trim())
      ) {
        combined += " " + lines[j].trim();
        j++;
      }
      result.push(combined);
      i = j;
      continue;
    }

    result.push(line);
    i++;
  }

  return result.join("\n");
}

/**
 * Infer paragraph breaks for inputs that arrive without blank lines.
 *
 * Runs after stitchLines, before paragraph-splitting. Inserts a blank line
 * before any line that clearly starts a new paragraph (heading marker,
 * numbered item, anchor word, or sentence boundary after terminal punctuation).
 */
function inferParagraphBreaks(text: string): string {
  const lines = text.split("\n");
  const out: string[] = [];

  for (let i = 0; i < lines.length; i++) {
    const cur = lines[i];
    const trimmed = cur.trim();
    const prevTrimmed = i > 0 ? lines[i - 1].trim() : "";

    if (trimmed === "") {
      out.push("");
      continue;
    }

    let startsNewPara = false;
    if (i > 0 && prevTrimmed !== "") {
      if (ROMAN_PREFIX.test(trimmed)) {
        // Confirm it's a real Roman numeral (avoid false positives like "ID")
        const m = trimmed.match(ROMAN_PREFIX);
        if (m && isRomanNumeral(m[1])) startsNewPara = true;
      } else if (NUM_PREFIX.test(trimmed)) {
        startsNewPara = true;
      } else if (ALPHA_LIST_PREFIX.test(trimmed)) {
        startsNewPara = true;
      } else if (ANCHOR_WORDS.test(trimmed)) {
        startsNewPara = true;
      } else if (
        /[.!?»”"]$/.test(prevTrimmed) &&
        /^[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ«"]/.test(trimmed) &&
        prevTrimmed.length > 30
      ) {
        // Sentence boundary heuristic — only when previous looks like a complete sentence
        startsNewPara = true;
      }
    }

    if (startsNewPara && out.length > 0 && out[out.length - 1] !== "") {
      out.push("");
    }
    out.push(cur);
  }

  return out.join("\n");
}

function collapseWhitespace(text: string): string {
  let result = text.replace(/\n{3,}/g, "\n\n");
  result = result
    .split("\n")
    .map((l) => l.trimEnd())
    .join("\n");
  return result.trim();
}

/**
 * Merge orphan paragraphs that are clearly continuations of the previous one.
 *
 * Conservative: only merges if the paragraph starts with lowercase (clear
 * continuation), or is a single non-heading word. Keeps short uppercase
 * paragraphs (legitimate short sentences, labels) intact.
 */
function mergeOrphanParagraphs(text: string): string {
  const paragraphs = text.split(/\n\n+/);
  const merged: string[] = [];

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) continue;

    const startsLowercase = /^[a-záàâãéèêíïóôõúüç]/.test(trimmed);
    const isListMarker = ALPHA_LIST_PREFIX.test(trimmed);
    const wordCount = trimmed.split(/\s+/).length;
    const isSingleWord = wordCount === 1 && trimmed.length < 20;
    const looksLikeNewPara =
      ROMAN_PREFIX.test(trimmed) ||
      /^\d+\s*[.)\-–—]/.test(trimmed) ||
      ANCHOR_WORDS.test(trimmed) ||
      isListMarker;

    if (
      merged.length > 0 &&
      !looksLikeNewPara &&
      (startsLowercase || isSingleWord)
    ) {
      merged[merged.length - 1] += " " + trimmed;
    } else {
      merged.push(trimmed);
    }
  }

  return merged.join("\n\n");
}

const MAX_PARAGRAPH_CHARS = 1500;

/**
 * Find sentence-boundary indices in `text` that are safe to split on.
 *
 * Walks the string in a single pass, tracking quoted regions («…» and "…")
 * so we never break in the middle of a citation. A boundary is recorded
 * when a terminal punctuation (`. ! ?`) is followed by whitespace and an
 * uppercase letter that begins the next sentence.
 *
 * Returns the indices of *next-sentence starts* (i.e. the slice point).
 * O(n), no backtracking — ReDoS-safe even for adversarial 200KB input.
 */
function findSafeSentenceBoundaries(text: string): number[] {
  const result: number[] = [];
  let quoteDepth = 0;
  let inStraightQuote = false;

  for (let i = 0; i < text.length - 2; i++) {
    const ch = text[i];

    if (ch === "«") {
      quoteDepth++;
      continue;
    }
    if (ch === "»") {
      quoteDepth = Math.max(0, quoteDepth - 1);
      continue;
    }
    if (ch === '"') {
      inStraightQuote = !inStraightQuote;
      continue;
    }

    if (quoteDepth > 0 || inStraightQuote) continue;
    if (ch !== "." && ch !== "!" && ch !== "?") continue;

    // Allow trailing closing quotes (e.g. `."` `.»`) before the whitespace.
    let j = i + 1;
    while (j < text.length && (text[j] === "»" || text[j] === '"')) j++;

    let sawSpace = false;
    while (j < text.length && /\s/.test(text[j])) {
      sawSpace = true;
      j++;
    }
    if (!sawSpace || j >= text.length) continue;

    if (/[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ]/.test(text[j])) {
      result.push(j);
    }
  }
  return result;
}

/**
 * Split any paragraph longer than MAX_PARAGRAPH_CHARS at the next available
 * safe sentence boundary, building chunks that hover near the cap. Paragraphs
 * dominated by a single citation (no safe boundaries) are kept intact.
 */
function splitLongParagraphs(text: string): string {
  const paragraphs = text.split(/\n\n+/);
  const out: string[] = [];

  for (const para of paragraphs) {
    if (para.length <= MAX_PARAGRAPH_CHARS) {
      out.push(para);
      continue;
    }

    const boundaries = findSafeSentenceBoundaries(para);
    if (boundaries.length === 0) {
      out.push(para);
      continue;
    }

    let start = 0;
    for (const b of boundaries) {
      if (b - start >= MAX_PARAGRAPH_CHARS) {
        out.push(para.slice(start, b).trim());
        start = b;
      }
    }
    out.push(para.slice(start).trim());
  }

  return out.join("\n\n");
}

/**
 * Decide whether a paragraph-sized line should render as <h3>.
 *
 * Headings are short (<= 80 chars), have a Roman/number prefix, and the
 * remaining label is either empty or a few uppercase-leading words without
 * inner commas/semicolons or trailing colons.
 */
function isHeadingLine(line: string): boolean {
  if (line.length > 80) return false;

  const m = line.match(/^((?:[IVXLC]+|\d{1,2})\s*[.)\-–—])\s*(.*)$/);
  if (!m) return false;

  const prefix = m[1];
  const rest = m[2].trim();
  const prefixCore = prefix.replace(/[.\-–—)\s]/g, "");

  const isRoman = /^[IVXLC]+$/.test(prefixCore);

  if (isRoman) {
    if (!isRomanNumeral(prefixCore)) return false;
    if (rest === "") return true;
    if (/[,;]/.test(rest)) return false;
    if (rest.endsWith(":")) return false;
    return true;
  }

  // Numbered: stricter — must be a short label
  if (rest === "") return false;
  if (rest.length > 50) return false;
  if (/[,;]/.test(rest)) return false;
  if (rest.endsWith(":")) return false;
  if (!/^[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ«"]/.test(rest)) return false;
  const words = rest.split(/\s+/);
  return words.length <= 4;
}

export function formatJuridicalText(raw: string | null | undefined): string {
  if (!raw) return "";

  let text = raw.replace(/\r\n/g, "\n").replace(/\r/g, "\n");

  text = stitchLines(text);
  text = inferParagraphBreaks(text);
  text = collapseWhitespace(text);
  text = mergeOrphanParagraphs(text);
  text = splitLongParagraphs(text);

  const paragraphs = text.split(/\n\n+/);
  const htmlParts: string[] = [];
  const slugCounts = new Map<string, number>();

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) continue;

    const singleLine = trimmed.replace(/\n/g, " ").replace(/\s+/g, " ").trim();

    if (singleLine.length <= 2 && /^[\d.,;:]+$/.test(singleLine)) continue;

    if (isHeadingLine(singleLine)) {
      const baseSlug = slugifyHeading(singleLine);
      const seen = slugCounts.get(baseSlug) ?? 0;
      slugCounts.set(baseSlug, seen + 1);
      const slug = seen === 0 ? baseSlug : `${baseSlug}-${seen + 1}`;
      htmlParts.push(
        `<h3 id="${slug}" class="mt-8 mb-3 text-base font-semibold text-neutral-900 dark:text-neutral-100">${escapeHtml(singleLine)}</h3>`,
      );
      continue;
    }

    if (singleLine.length < 100 && /^Acordam\s/i.test(singleLine)) {
      htmlParts.push(
        `<p class="mb-4 text-center font-medium italic">${escapeHtml(singleLine)}</p>`,
      );
      continue;
    }

    htmlParts.push(`<p class="mb-4">${escapeHtml(singleLine)}</p>`);
  }

  return htmlParts.join("\n");
}

/**
 * Format sumário text — same stitching but simpler output.
 */
export function formatSumario(raw: string | null | undefined): string {
  if (!raw) return "";

  let text = raw.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  text = stitchLines(text);
  text = inferParagraphBreaks(text);
  text = collapseWhitespace(text);
  text = mergeOrphanParagraphs(text);

  const paragraphs = text.split(/\n\n+/);
  const htmlParts: string[] = [];

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) continue;

    const singleLine = trimmed.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
    if (singleLine.length <= 2 && /^[\d.,;:]+$/.test(singleLine)) continue;

    htmlParts.push(`<p class="mb-3">${escapeHtml(singleLine)}</p>`);
  }

  return htmlParts.join("\n");
}
