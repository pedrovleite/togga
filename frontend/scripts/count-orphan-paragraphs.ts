// Count "orphan" paragraphs in the formatted output of the 5 reference
// fixtures — a paragraph counts as orphan if its visible text is shorter
// than 8 chars OR is composed entirely of digits, whitespace, hyphens,
// punctuation, and degree markers.
//
// Run from frontend/:
//   node --experimental-strip-types scripts/count-orphan-paragraphs.ts

import { readFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { formatJuridicalText } from "../app/lib/format-text.ts";

const __dirname = dirname(fileURLToPath(import.meta.url));
const FIX = join(__dirname, "..", "app", "lib", "__fixtures__");

const IDS = ["251818", "251380", "245273", "245268", "6496"];

const ORPHAN_RE = /^[\d\s\-–—.,;:ªº]+$/;
const PARA_RE = /<p[^>]*>([\s\S]*?)<\/p>/g;
const TAG_RE = /<[^>]+>/g;

function unescapeHtml(s: string): string {
  return s
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}

let totalParas = 0;
let totalOrphans = 0;
const perFile: { id: string; paras: number; orphans: number; examples: string[] }[] = [];

for (const id of IDS) {
  const p = join(FIX, `acordao-${id}.json`);
  if (!existsSync(p)) {
    console.error(`skip ${id}: fixture missing`);
    continue;
  }
  const raw = JSON.parse(readFileSync(p, "utf-8"));
  const html = formatJuridicalText(raw.texto_integral ?? "");
  let m: RegExpExecArray | null;
  let paras = 0;
  let orphans = 0;
  const examples: string[] = [];
  PARA_RE.lastIndex = 0;
  while ((m = PARA_RE.exec(html)) !== null) {
    paras++;
    const text = unescapeHtml(m[1].replace(TAG_RE, "")).trim();
    if (text.length < 8 || ORPHAN_RE.test(text)) {
      orphans++;
      if (examples.length < 5) examples.push(text);
    }
  }
  totalParas += paras;
  totalOrphans += orphans;
  perFile.push({ id, paras, orphans, examples });
}

console.log("| ID | <p> total | órfãos | %    | exemplos |");
console.log("|---|---|---|---|---|");
for (const r of perFile) {
  const pct = r.paras ? ((100 * r.orphans) / r.paras).toFixed(1) : "0.0";
  const ex = r.examples.map((e) => `\`${e.slice(0, 40)}\``).join(", ");
  console.log(`| ${r.id} | ${r.paras} | ${r.orphans} | ${pct}% | ${ex || "—"} |`);
}
const totalPct = totalParas ? ((100 * totalOrphans) / totalParas).toFixed(2) : "0.00";
console.log(`\nTotal: ${totalOrphans}/${totalParas} (${totalPct}%)`);
