"use client";

import { useRouter } from "next/navigation";
import type { MouseEvent } from "react";
import { POP_INTENT_KEY, popNavStack } from "./internal-path-tracker";

export function BackToSearchLink() {
  const router = useRouter();

  function handleClick(e: MouseEvent<HTMLAnchorElement>) {
    // Preserve cmd/ctrl-click (new tab), shift-click (new window) e
    // middle-click — só intercepta o primary click sem modifiers.
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) {
      return;
    }
    e.preventDefault();

    // Pop do trail do user. Sinalizamos o tracker via POP_INTENT_KEY
    // para que não volte a empilhar o path de origem quando o
    // useEffect disparar pós-navegação (issue #79).
    const target = popNavStack() ?? "/search";
    try {
      sessionStorage.setItem(POP_INTENT_KEY, "1");
    } catch {
      // ignorar — pior caso o path actual fica no stack novamente.
    }
    router.push(target);
  }

  return (
    <a
      href="/search"
      onClick={handleClick}
      className="inline-block rounded text-sm text-neutral-500 transition hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-neutral-400 dark:focus-visible:ring-white"
    >
      ← Voltar
    </a>
  );
}
