// Run: node --experimental-strip-types app/lib/site-url.test.ts
import { SITE_URL, absoluteUrl, truncateForMeta } from "./site-url.ts";

let failed = 0;
function assert(cond: boolean, msg: string) {
  if (!cond) {
    console.error("FAIL:", msg);
    failed++;
  } else {
    console.log("ok:  ", msg);
  }
}

// SITE_URL has no trailing slash (env or fallback)
assert(!SITE_URL.endsWith("/"), "SITE_URL has no trailing slash");
assert(/^https?:\/\//.test(SITE_URL), "SITE_URL starts with http(s)");

// absoluteUrl
assert(absoluteUrl("/acordao/123") === `${SITE_URL}/acordao/123`, "path with leading slash");
assert(absoluteUrl("acordao/123") === `${SITE_URL}/acordao/123`, "path without leading slash");
assert(
  absoluteUrl("https://other.example/x") === "https://other.example/x",
  "absolute URL passes through",
);
assert(
  absoluteUrl("http://insecure.example") === "http://insecure.example",
  "http URL passes through",
);

// truncateForMeta
assert(truncateForMeta(null) === "", "null → empty string");
assert(truncateForMeta(undefined) === "", "undefined → empty string");
assert(truncateForMeta("") === "", "empty → empty");
assert(truncateForMeta("hello") === "hello", "short text unchanged");
assert(
  truncateForMeta("  spaced   text\nwith\tnewlines  ") === "spaced text with newlines",
  "whitespace collapsed",
);
assert(
  truncateForMeta("<p>HTML <b>tags</b> removed</p>") === "HTML tags removed",
  "HTML stripped",
);

// Truncation
const long = "a".repeat(200);
const truncated = truncateForMeta(long, 160);
assert(truncated.length === 160, `160 chars limit (got ${truncated.length})`);
assert(truncated.endsWith("…"), "truncated ends with ellipsis");
assert(truncated.slice(0, 159) === "a".repeat(159), "first 159 chars preserved");

// Default max=160
const default160 = truncateForMeta("x".repeat(200));
assert(default160.length === 160, "default max=160");

// Edge: exactly at limit doesn't truncate
const exact = "x".repeat(160);
assert(truncateForMeta(exact, 160) === exact, "exact-length text untouched");

if (failed > 0) {
  console.error(`\n${failed} test(s) failed`);
  process.exit(1);
}
console.log("\nAll tests passed.");
