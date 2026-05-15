// Dump 5 reference acórdãos as JSON fixtures for format-text snapshot tests.
//
// Run:
//   node --experimental-strip-types scripts/dump-acordao-fixtures.ts
//
// Requires the dev server (or a tunnel to prod) running on
// http://localhost:3000 — fetches via `/api/acordaos/:id`.

import { mkdirSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const FIXTURES_DIR = join(__dirname, "..", "app", "lib", "__fixtures__");
const API = process.env.TOGGA_API ?? "http://localhost:3000/api";

const REFERENCE_IDS = ["251818", "251380", "245273", "245268", "6496"];

const KEEP_FIELDS = [
  "id",
  "tribunal",
  "tribunal_nome",
  "processo",
  "sumario",
  "texto_integral",
  "tem_texto_integral",
  "data_sessao",
  "descritores",
  "relator",
];

mkdirSync(FIXTURES_DIR, { recursive: true });

let written = 0;
for (const id of REFERENCE_IDS) {
  const res = await fetch(`${API}/acordaos/${id}`);
  if (!res.ok) {
    console.error(`FAIL ${id}: ${res.status}`);
    continue;
  }
  const full = await res.json();
  const trimmed: Record<string, unknown> = {};
  for (const f of KEEP_FIELDS) {
    if (f in full) trimmed[f] = full[f];
  }
  const path = join(FIXTURES_DIR, `acordao-${id}.json`);
  writeFileSync(path, JSON.stringify(trimmed, null, 2) + "\n", "utf-8");
  const tiLen = (full.texto_integral ?? "").length;
  console.log(`ok ${id}  ti=${tiLen}`);
  written++;
}

console.log(`\nWrote ${written}/${REFERENCE_IDS.length} fixtures to ${FIXTURES_DIR}`);
