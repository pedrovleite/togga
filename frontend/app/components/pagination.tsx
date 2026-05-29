"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

export function Pagination({
  total,
  page,
  perPage,
}: {
  total: number;
  page: number;
  perPage: number;
}) {
  const totalPages = Math.ceil(total / perPage);
  const router = useRouter();
  const searchParams = useSearchParams();

  const goToPage = useCallback(
    (p: number) => {
      const params = new URLSearchParams(searchParams.toString());
      params.set("page", String(p));
      router.push(`/search?${params.toString()}`);
      window.scrollTo({ top: 0, behavior: "smooth" });
    },
    [router, searchParams],
  );

  if (totalPages <= 1) return null;

  // Desktop: até 7 botões de página (current ±3). Mobile: só
  // current ±1 (3 botões) — ver className `hidden sm:inline-flex` abaixo.
  const pages: number[] = [];
  const start = Math.max(1, page - 3);
  const end = Math.min(totalPages, start + 6);
  for (let i = start; i <= end; i++) pages.push(i);

  return (
    <nav className="mt-8 flex items-center justify-center gap-1">
      <button
        onClick={() => goToPage(page - 1)}
        disabled={page <= 1}
        className="rounded-md px-2 py-2 text-sm font-medium text-neutral-600 transition hover:bg-neutral-100 disabled:pointer-events-none disabled:opacity-30 sm:px-3 dark:text-neutral-400 dark:hover:bg-neutral-800"
        aria-label="Página anterior"
      >
        <span className="hidden sm:inline">Anterior</span>
        <span className="sm:hidden" aria-hidden="true">←</span>
      </button>

      {pages.map((p) => {
        const isCurrent = p === page;
        const isNear = Math.abs(p - page) <= 1;
        return (
          <button
            key={p}
            onClick={() => goToPage(p)}
            className={`rounded-md px-3 py-2 text-sm font-medium transition ${
              isCurrent
                ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900"
                : "text-neutral-600 hover:bg-neutral-100 dark:text-neutral-400 dark:hover:bg-neutral-800"
            } ${isNear ? "" : "hidden sm:inline-flex"}`}
          >
            {p}
          </button>
        );
      })}

      <button
        onClick={() => goToPage(page + 1)}
        disabled={page >= totalPages}
        className="rounded-md px-2 py-2 text-sm font-medium text-neutral-600 transition hover:bg-neutral-100 disabled:pointer-events-none disabled:opacity-30 sm:px-3 dark:text-neutral-400 dark:hover:bg-neutral-800"
        aria-label="Página seguinte"
      >
        <span className="hidden sm:inline">Seguinte</span>
        <span className="sm:hidden" aria-hidden="true">→</span>
      </button>
    </nav>
  );
}
