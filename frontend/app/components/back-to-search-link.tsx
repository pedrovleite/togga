"use client";

import { useRouter } from "next/navigation";
import type { MouseEvent } from "react";

export function BackToSearchLink() {
  const router = useRouter();

  function handleClick(e: MouseEvent<HTMLAnchorElement>) {
    // Preserve cmd/ctrl-click (new tab), shift-click (new window) and
    // middle-click — only intercept the plain primary click.
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) {
      return;
    }
    e.preventDefault();
    // window.history.length > 1 means there is a previous entry to go to;
    // otherwise the user landed here directly (deep link / new tab) and
    // we fall back to /search instead of leaving the site.
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back();
    } else {
      router.push("/search");
    }
  }

  return (
    <a
      href="/search"
      onClick={handleClick}
      className="inline-block rounded text-sm text-neutral-500 transition hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:focus-visible:ring-white"
    >
      ← Voltar à pesquisa
    </a>
  );
}
