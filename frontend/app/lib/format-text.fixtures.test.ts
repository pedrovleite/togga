// Snapshot test for formatJuridicalText against 5 reference acórdãos.
//
// Run from frontend/:
//   node --experimental-strip-types app/lib/format-text.fixtures.test.ts
//
// First run (no snapshot yet) writes the snapshot and reports "saved".
// Subsequent runs compare and FAIL if the HTML changed.
//
// Re-baseline:
//   UPDATE_SNAPSHOTS=1 node --experimental-strip-types app/lib/format-text.fixtures.test.ts

import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { formatJuridicalText, formatSumario } from "./format-text.ts";

const __dirname = dirname(fileURLToPath(import.meta.url));
const FIX = join(__dirname, "__fixtures__");
const SNAP = join(FIX, "snapshots");
const UPDATE = process.env.UPDATE_SNAPSHOTS === "1";

mkdirSync(SNAP, { recursive: true });

const IDS = ["251818", "251380", "245273", "245268", "6496"];

let failed = 0;
let saved = 0;
let passed = 0;

for (const id of IDS) {
  const fixturePath = join(FIX, `acordao-${id}.json`);
  if (!existsSync(fixturePath)) {
    console.error(`FAIL ${id}: fixture missing — run scripts/dump-acordao-fixtures.ts`);
    failed++;
    continue;
  }
  const raw = JSON.parse(readFileSync(fixturePath, "utf-8"));
  const html =
    formatJuridicalText(raw.texto_integral ?? "") +
    "\n<!-- sumario -->\n" +
    formatSumario(raw.sumario ?? "");

  const snapPath = join(SNAP, `acordao-${id}.html`);
  if (!existsSync(snapPath) || UPDATE) {
    writeFileSync(snapPath, html, "utf-8");
    console.log(`saved ${id}  ${UPDATE ? "(updated)" : "(new)"}  bytes=${html.length}`);
    saved++;
    continue;
  }
  const expected = readFileSync(snapPath, "utf-8");
  if (expected === html) {
    console.log(`ok    ${id}  bytes=${html.length}`);
    passed++;
  } else {
    failed++;
    // Compute a tiny diff hint (line counts)
    const expLines = expected.split("\n").length;
    const gotLines = html.split("\n").length;
    console.error(
      `FAIL  ${id}  expected ${expected.length}b/${expLines}L, got ${html.length}b/${gotLines}L`,
    );
    // Show first divergent line
    const a = expected.split("\n");
    const b = html.split("\n");
    const lim = Math.min(a.length, b.length);
    for (let i = 0; i < lim; i++) {
      if (a[i] !== b[i]) {
        console.error(`       first diff at line ${i + 1}:`);
        console.error(`       expected: ${a[i].slice(0, 120)}`);
        console.error(`       got     : ${b[i].slice(0, 120)}`);
        break;
      }
    }
  }
}

console.log(`\n${passed} passed, ${saved} saved, ${failed} failed`);
if (failed > 0) {
  console.error("Snapshots changed — review diff and re-run with UPDATE_SNAPSHOTS=1 to accept.");
  process.exit(1);
}
