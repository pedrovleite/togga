"use client";

import { useRouter } from "next/navigation";
import type { MouseEvent } from "react";
import { LAST_INTERNAL_PATH_KEY } from "./internal-path-tracker";

export function BackToSearchLink() {
  const router = useRouter();

  function handleClick(e: MouseEvent<HTMLAnchorElement>) {
    // Preserve cmd/ctrl-click (new tab), shift-click (new window) and
    // middle-click — only intercept the plain primary click.
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) {
      return;
    }
    e.preventDefault();

    // Prefer the last internal path tracked by InternalPathTracker, so that
    // /search → /acordao/X → /acordao/Y → "voltar" lands on /acordao/X and a
    // deep-link entry (no internal history) falls back to /search.
    let target = "/search";
    try {
      const stored = sessionStorage.getItem(LAST_INTERNAL_PATH_KEY);
      if (stored) target = stored;
    } catch {
      // sessionStorage disabled — keep /search fallback.
    }
    router.push(target);
  }

  return (
    <a
      href="/search"
      onClick={handleClick}
      className="inline-block rounded text-sm text-neutral-500 transition hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-neutral-400 dark:focus-visible:ring-white"
    >
      ← Voltar à pesquisa
    </a>
  );
}
