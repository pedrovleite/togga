// Run: node --experimental-strip-types app/lib/use-auth-me.test.ts
// (from the frontend/ directory)
//
// Tests the pure derivation logic. The React hook itself is tested visually
// via the components that consume it (Stories 2.2/2.3).
import { deriveAuthMeState, type AuthMeData } from "./use-auth-me.ts";

let failed = 0;
function assert(cond: boolean, msg: string) {
  if (!cond) {
    console.error("FAIL:", msg);
    failed++;
  } else {
    console.log("ok:  ", msg);
  }
}

// --- Loading state
{
  const s = deriveAuthMeState(null, true);
  assert(s.isLoading === true, "loading: isLoading=true");
  assert(s.isAnonymous === false, "loading: isAnonymous=false (don't show CTA mid-flight)");
  assert(s.isAuthenticated === false, "loading: isAuthenticated=false");
  assert(s.isFree === false && s.isPro === false && s.isAdmin === false, "loading: all role flags false");
}

// --- Anonymous (after fetch resolved as 401)
{
  const s = deriveAuthMeState(null, false);
  assert(s.isLoading === false, "anon: isLoading=false");
  assert(s.isAnonymous === true, "anon: isAnonymous=true");
  assert(s.isAuthenticated === false, "anon: isAuthenticated=false");
  assert(s.data === null, "anon: data=null");
}

// --- Free user
{
  const data: AuthMeData = {
    id: 1, email: "free@x.com", nome: "Free", plano: "free",
    plano_ativo_ate: null, is_admin: false,
  };
  const s = deriveAuthMeState(data, false);
  assert(s.isAuthenticated === true, "free: isAuthenticated=true");
  assert(s.isFree === true, "free: isFree=true");
  assert(s.isPro === false, "free: isPro=false");
  assert(s.isAdmin === false, "free: isAdmin=false");
  assert(s.isAnonymous === false, "free: isAnonymous=false");
}

// --- Pro user
{
  const data: AuthMeData = {
    id: 2, email: "pro@x.com", nome: "Pro", plano: "pro",
    plano_ativo_ate: "2027-01-01", is_admin: false,
  };
  const s = deriveAuthMeState(data, false);
  assert(s.isPro === true, "pro: isPro=true");
  assert(s.isFree === false, "pro: isFree=false");
  assert(s.isAdmin === false, "pro: isAdmin=false");
}

// --- Admin (free underlying plano)
{
  const data: AuthMeData = {
    id: 3, email: "admin@x.com", nome: "Admin", plano: "free",
    plano_ativo_ate: null, is_admin: true,
  };
  const s = deriveAuthMeState(data, false);
  assert(s.isAdmin === true, "admin(free): isAdmin=true");
  assert(s.isFree === false, "admin(free): isFree=false (admin takes precedence)");
  assert(s.isPro === false, "admin(free): isPro=false");
}

// --- Admin (pro underlying plano) — admin still flagged
{
  const data: AuthMeData = {
    id: 4, email: "admin-pro@x.com", nome: "AdminPro", plano: "pro",
    plano_ativo_ate: "2027-01-01", is_admin: true,
  };
  const s = deriveAuthMeState(data, false);
  assert(s.isAdmin === true, "admin(pro): isAdmin=true");
  assert(s.isPro === true, "admin(pro): isPro=true (orthogonal to admin)");
  assert(s.isFree === false, "admin(pro): isFree=false");
}

if (failed > 0) {
  console.error(`\n${failed} test(s) failed`);
  process.exit(1);
}
console.log("\nAll tests passed.");
