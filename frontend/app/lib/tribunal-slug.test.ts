// Run: node --experimental-strip-types app/lib/tribunal-slug.test.ts
import { TRIBUNAL_SLUGS, tribunalHref } from "./tribunal-slug.ts";

let failed = 0;
function assert(cond: boolean, msg: string) {
  if (!cond) {
    console.error("FAIL:", msg);
    failed++;
  } else {
    console.log("ok:  ", msg);
  }
}

// All 11 known tribunais map to /tribunal/<lowercase>
for (const [sigla, slug] of Object.entries(TRIBUNAL_SLUGS)) {
  assert(tribunalHref(sigla) === `/tribunal/${slug}`, `${sigla} → /tribunal/${slug}`);
}

// Case-insensitive
assert(tribunalHref("stj") === "/tribunal/stj", "lowercase 'stj' resolves");
assert(tribunalHref(" STJ ") === "/tribunal/stj", "whitespace tolerated");

// Unknown sigla → search filter (not 404)
assert(
  tribunalHref("XYZ") === "/search?tribunal=XYZ",
  "unknown sigla falls back to search filter",
);
assert(
  tribunalHref("TRIBUNAL NOVO") === "/search?tribunal=TRIBUNAL%20NOVO",
  "unknown sigla with space is URL-encoded",
);

// Edge cases — never throws, never returns invalid URL
assert(tribunalHref("") === "/search?tribunal=", "empty sigla doesn't crash");

if (failed > 0) {
  console.error(`\n${failed} test(s) failed`);
  process.exit(1);
}
console.log("\nAll tests passed.");
