"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export default function Home() {
  const router = useRouter();
  const [query, setQuery] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (q) {
      router.push(`/search?q=${encodeURIComponent(q)}`);
    }
  }

  return (
    <div className="flex flex-1 flex-col items-center justify-center px-4 py-24">
      <div className="w-full max-w-xl text-center">
        <h1 className="text-5xl font-bold tracking-tight">Togga</h1>
        <p className="mt-3 text-lg text-neutral-600 dark:text-neutral-400">
          Jurisprudencia portuguesa, finalmente legivel
        </p>

        <form onSubmit={handleSubmit} className="mt-8">
          <div className="relative">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Pesquisar acordaos, descritores, processos..."
              className="w-full rounded-xl border border-neutral-300 bg-white px-5 py-3.5 text-base shadow-sm outline-none transition placeholder:text-neutral-400 focus:border-neutral-500 focus:ring-2 focus:ring-neutral-200 dark:border-neutral-700 dark:bg-neutral-900 dark:placeholder:text-neutral-500 dark:focus:border-neutral-500 dark:focus:ring-neutral-800"
              autoFocus
            />
            <button
              type="submit"
              className="absolute top-1/2 right-3 -translate-y-1/2 rounded-lg bg-neutral-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-neutral-700 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
            >
              Pesquisar
            </button>
          </div>
        </form>

        <div className="mt-12 flex items-center justify-center gap-8 text-sm text-neutral-500">
          <div>
            <span className="block text-2xl font-semibold text-foreground">
              --
            </span>
            Acordaos
          </div>
          <div className="h-8 w-px bg-neutral-200 dark:bg-neutral-700" />
          <div>
            <span className="block text-2xl font-semibold text-foreground">
              --
            </span>
            Tribunais
          </div>
          <div className="h-8 w-px bg-neutral-200 dark:bg-neutral-700" />
          <div>
            <span className="block text-2xl font-semibold text-foreground">
              --
            </span>
            Descritores
          </div>
        </div>

        <p className="mt-8 text-xs text-neutral-400">
          Experimente: responsabilidade civil, divorcio, contrato de trabalho
        </p>
      </div>
    </div>
  );
}
