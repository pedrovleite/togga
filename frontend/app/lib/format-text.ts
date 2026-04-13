/**
 * Format raw DGSI text (sumário or texto integral) into clean HTML.
 *
 * Handles:
 * - Collapse excessive blank lines (3+ → 2)
 * - Detect section headings (I., II., III., "I – Relatório", etc.)
 * - Detect numbered points (1., 2., 1º., a), b))
 * - Clean up footnote markers (standalone numbers on their own line)
 * - Basic paragraph wrapping
 */

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// Roman numeral pattern: I, II, III, IV, V, VI, VII, VIII, IX, X, XI, XII, etc.
const ROMAN = /^(X{0,3})(IX|IV|V?I{0,3})$/;

function isRomanNumeral(s: string): boolean {
  return ROMAN.test(s.trim().toUpperCase()) && s.trim().length > 0;
}

// Section heading patterns
const SECTION_HEADING =
  /^((?:[IVXLC]+|[0-9]+)\s*[.)\-–—]\s*)(.+)/;

// Numbered point patterns: "1.", "2.", "1º.", "a)", "b)"
const NUMBERED_POINT =
  /^(\d+[º.)]|\d+\.\d+[.)]\s|[a-z]\))\s/i;

export function formatJuridicalText(raw: string | null | undefined): string {
  if (!raw) return "";

  // Normalize line endings
  let text = raw.replace(/\r\n/g, "\n").replace(/\r/g, "\n");

  // Collapse 3+ consecutive newlines to 2
  text = text.replace(/\n{3,}/g, "\n\n");

  // Remove trailing whitespace from lines
  text = text
    .split("\n")
    .map((line) => line.trimEnd())
    .join("\n");

  // Remove leading/trailing whitespace
  text = text.trim();

  // Split into paragraphs (separated by blank lines)
  const paragraphs = text.split(/\n\n+/);

  const htmlParts: string[] = [];

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) continue;

    const escaped = escapeHtml(trimmed);
    const singleLine = trimmed.replace(/\n/g, " ").trim();

    // Skip standalone single digits (footnote markers)
    if (/^\d{1,2}$/.test(singleLine)) continue;

    // Check if it's a section heading
    const headingMatch = singleLine.match(SECTION_HEADING);
    if (
      headingMatch &&
      singleLine.length < 120 &&
      (isRomanNumeral(headingMatch[1].replace(/[.\-–—)\s]/g, "")) ||
        /^\d+[.)]\s/.test(singleLine))
    ) {
      // Short line with roman numeral or number prefix → heading
      const headingText = escapeHtml(singleLine);
      htmlParts.push(
        `<h3 class="mt-8 mb-3 text-base font-semibold text-neutral-900 dark:text-neutral-100">${headingText}</h3>`,
      );
      continue;
    }

    // Check for "Acordam em..." lines (common opening)
    if (
      singleLine.length < 100 &&
      /^Acordam\s/i.test(singleLine)
    ) {
      htmlParts.push(
        `<p class="mb-4 text-center font-medium italic">${escapeHtml(singleLine)}</p>`,
      );
      continue;
    }

    // Regular paragraph — preserve internal newlines as <br>
    const formatted = escaped.replace(/\n/g, "<br>");
    htmlParts.push(`<p class="mb-4">${formatted}</p>`);
  }

  return htmlParts.join("\n");
}

/**
 * Format sumário text — simpler than texto integral.
 * Handles roman numeral sections and excessive whitespace.
 */
export function formatSumario(raw: string | null | undefined): string {
  if (!raw) return "";

  let text = raw.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  text = text.replace(/\n{3,}/g, "\n\n");
  text = text.trim();

  const paragraphs = text.split(/\n\n+/);
  const htmlParts: string[] = [];

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) continue;

    const escaped = escapeHtml(trimmed);
    const formatted = escaped.replace(/\n/g, "<br>");
    htmlParts.push(`<p class="mb-3">${formatted}</p>`);
  }

  return htmlParts.join("\n");
}
