"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef } from "react";

/**
 * Stack de paths internos para a feature "← Voltar à pesquisa".
 * Bug #79: 1-valor sessionStorage criava loops quando user navegava
 * entre acordaos via citações. Stack permite pop sucessivo — cada
 * click no link anda 1 passo no trail do user.
 */
export const NAV_STACK_KEY = "togga.navStack";
const MAX_STACK = 50;

/**
 * Flag set por `BackToSearchLink` antes de `router.push`. Sinaliza ao
 * tracker que esta navegação é um pop (não devemos voltar a empilhar
 * o path de origem). Consumido + limpo na primeira observação.
 */
export const POP_INTENT_KEY = "togga.popIntent";

export function readNavStack(): string[] {
  try {
    const raw = sessionStorage.getItem(NAV_STACK_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((p): p is string => typeof p === "string") : [];
  } catch {
    return [];
  }
}

function writeNavStack(stack: string[]) {
  try {
    sessionStorage.setItem(NAV_STACK_KEY, JSON.stringify(stack));
  } catch {
    // sessionStorage indisponível — falha silenciosa, link cai para /search.
  }
}

export function popNavStack(): string | null {
  const stack = readNavStack();
  const last = stack.pop();
  writeNavStack(stack);
  return last ?? null;
}

function pushNavStack(path: string) {
  const stack = readNavStack();
  // Dedup de navegações consecutivas idênticas (ex.: refresh ou
  // pushState com mesmo URL) — não polui o stack.
  if (stack[stack.length - 1] === path) return;
  stack.push(path);
  if (stack.length > MAX_STACK) {
    // Trim do mais antigo — visitar 50+ paginas é raro, mas evita
    // sessionStorage cheia (geralmente cap em ~5MB por origem).
    stack.splice(0, stack.length - MAX_STACK);
  }
  writeNavStack(stack);
}

function InternalPathTrackerInner() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const previousRef = useRef<string | null>(null);

  useEffect(() => {
    const qs = searchParams.toString();
    const fullPath = qs ? `${pathname}?${qs}` : pathname;

    if (previousRef.current !== null && previousRef.current !== fullPath) {
      let isPop = false;
      try {
        isPop = sessionStorage.getItem(POP_INTENT_KEY) === "1";
        if (isPop) sessionStorage.removeItem(POP_INTENT_KEY);
      } catch {
        // ignorar — assume push normal.
      }
      if (!isPop) {
        pushNavStack(previousRef.current);
      }
    }
    previousRef.current = fullPath;
  }, [pathname, searchParams]);

  return null;
}

export function InternalPathTracker() {
  return (
    <Suspense fallback={null}>
      <InternalPathTrackerInner />
    </Suspense>
  );
}
