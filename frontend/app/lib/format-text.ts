/**
 * Format raw DGSI text (sumário or texto integral) into clean HTML.
 *
 * The DGSI HTML parser (BeautifulSoup get_text) produces fragmented lines:
 *   "3\n.\nDas custas"  → should be "3. Das custas"
 *   "ex\nvi\ndo artigo" → should be "ex vi do artigo"
 *
 * This module stitches fragments back together before formatting.
 */

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

const ROMAN = /^(X{0,3})(IX|IV|V?I{0,3})$/;

function isRomanNumeral(s: string): boolean {
  return ROMAN.test(s.trim().toUpperCase()) && s.trim().length > 0;
}

/**
 * Stitch fragmented lines back into proper sentences.
 *
 * Rules:
 * 1. A line that is just punctuation (".", ",", ";", ":") → append to previous line
 * 2. A line that is just a number (1-3 digits) → join with next line(s) to form "3. Das custas"
 * 3. A very short line (< 4 chars, not a Roman numeral) followed by continuation → join
 * 4. A line starting with lowercase → continuation of previous line
 * 5. Lines that are common inline Latin phrases split across lines → join
 */
function stitchLines(text: string): string {
  const lines = text.split("\n");
  const result: string[] = [];

  let i = 0;
  while (i < lines.length) {
    const line = lines[i].trimEnd();
    const nextLine = i + 1 < lines.length ? lines[i + 1].trimEnd() : "";

    // Empty line → keep as paragraph separator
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

    // Line is just a number (1-3 digits) — likely "3\n.\nDas custas"
    if (/^\d{1,3}$/.test(line.trim())) {
      // Look ahead: is next line just "." or starts with "."?
      let combined = line.trim();
      let j = i + 1;

      // Consume following punctuation-only lines
      while (j < lines.length && /^[.,;:)]+$/.test(lines[j].trim())) {
        combined += lines[j].trim();
        j++;
      }

      // Consume following empty lines
      while (j < lines.length && lines[j].trim() === "") {
        j++;
      }

      // If next non-empty line starts with uppercase (heading text), join
      if (j < lines.length && lines[j].trim().length > 0) {
        combined += " " + lines[j].trim();
        result.push(combined);
        i = j + 1;
        continue;
      }

      // Otherwise just skip the orphan number (footnote marker)
      i++;
      continue;
    }

    // Next line starts with lowercase → continuation of current line
    // Keep joining as long as subsequent lines also start with lowercase
    if (
      nextLine.trim().length > 0 &&
      /^[a-záàâãéèêíïóôõúüç]/.test(nextLine.trim())
    ) {
      let combined = line.trimEnd() + " " + nextLine.trim();
      let j = i + 2;
      while (
        j < lines.length &&
        lines[j].trim().length > 0 &&
        /^[a-záàâãéèêíïóôõúüç]/.test(lines[j].trim())
      ) {
        combined += " " + lines[j].trim();
        j++;
      }
      result.push(combined);
      i = j;
      continue;
    }

    // Default: keep line as-is
    result.push(line);
    i++;
  }

  return result.join("\n");
}

/**
 * Second pass: collapse remaining excessive blank lines and
 * join lines within a paragraph that were split by HTML elements.
 */
function collapseWhitespace(text: string): string {
  // Collapse 3+ newlines to 2 (paragraph break)
  let result = text.replace(/\n{3,}/g, "\n\n");

  // Remove trailing whitespace
  result = result
    .split("\n")
    .map((l) => l.trimEnd())
    .join("\n");

  return result.trim();
}

/**
 * Third pass: merge orphan paragraphs (short fragments like single words)
 * back into the previous paragraph. This handles cases where the HTML
 * parser split a sentence across multiple blank-line-separated blocks:
 *   "desconsideradas\n\npelo\n\ncoletivo\n\ndo\n\nTRL,"
 *   → "desconsideradas pelo coletivo do TRL,"
 */
function mergeOrphanParagraphs(text: string): string {
  const paragraphs = text.split(/\n\n+/);
  const merged: string[] = [];

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) continue;

    // A "short fragment" is a paragraph with very few words (1-3)
    // that doesn't look like a heading or standalone content
    const wordCount = trimmed.split(/\s+/).length;
    const isShort = wordCount <= 3 && trimmed.length < 40;
    const isNotHeading =
      !/^[IVXLC]+\s*[.)\-–—]/.test(trimmed) &&
      !/^\d+\s*[.)]/.test(trimmed) &&
      !/^Acordam\s/i.test(trimmed);

    if (isShort && isNotHeading && merged.length > 0) {
      // Append to previous paragraph
      merged[merged.length - 1] += " " + trimmed;
    } else {
      merged.push(trimmed);
    }
  }

  return merged.join("\n\n");
}

const SECTION_HEADING = /^((?:[IVXLC]+|[0-9]+)\s*[.)\-–—]\s*)(.+)/;

export function formatJuridicalText(raw: string | null | undefined): string {
  if (!raw) return "";

  // Normalize line endings
  let text = raw.replace(/\r\n/g, "\n").replace(/\r/g, "\n");

  // Phase 1: Stitch fragmented lines (within same paragraph)
  text = stitchLines(text);

  // Phase 2: Collapse whitespace
  text = collapseWhitespace(text);

  // Phase 3: Merge orphan paragraphs (single words as separate paragraphs)
  text = mergeOrphanParagraphs(text);

  // Phase 3: Split into paragraphs and format
  const paragraphs = text.split(/\n\n+/);
  const htmlParts: string[] = [];

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) continue;

    const singleLine = trimmed.replace(/\n/g, " ").replace(/\s+/g, " ").trim();

    // Skip very short orphan content (leftover markers)
    if (singleLine.length <= 2 && /^[\d.,;:]+$/.test(singleLine)) continue;

    // Check if it's a section heading
    const headingMatch = singleLine.match(SECTION_HEADING);
    if (
      headingMatch &&
      singleLine.length < 120 &&
      (isRomanNumeral(headingMatch[1].replace(/[.\-–—)\s]/g, "")) ||
        /^\d+[.)]\s/.test(singleLine))
    ) {
      const headingText = escapeHtml(singleLine);
      htmlParts.push(
        `<h3 class="mt-8 mb-3 text-base font-semibold text-neutral-900 dark:text-neutral-100">${headingText}</h3>`,
      );
      continue;
    }

    // "Acordam em..." opening
    if (singleLine.length < 100 && /^Acordam\s/i.test(singleLine)) {
      htmlParts.push(
        `<p class="mb-4 text-center font-medium italic">${escapeHtml(singleLine)}</p>`,
      );
      continue;
    }

    // Regular paragraph
    const escaped = escapeHtml(singleLine);
    htmlParts.push(`<p class="mb-4">${escaped}</p>`);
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
