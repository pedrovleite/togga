"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

const TRIBUNAIS = [
  "STJ", "STA", "TC", "TCON",
  "TRL", "TRP", "TRC", "TRG", "TRE",
  "TCAS", "TCAN",
];

interface SearchBarProps {
  defaultValue?: string;
  autoFocus?: boolean;
  showTribunais?: boolean;
}

export function SearchBar(props: SearchBarProps) {
  return (
    <Suspense fallback={<div className="h-14 w-full rounded-xl bg-neutral-100 dark:bg-neutral-900" />}>
      <SearchBarInner {...props} />
    </Suspense>
  );
}

function SearchBarInner({
  defaultValue = "",
  autoFocus = true,
  showTribunais = false,
}: SearchBarProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [query, setQuery] = useState(defaultValue);

  const paramTribunais = searchParams.getAll("tribunal");
  const [selected, setSelected] = useState<string[]>(
    paramTribunais.length > 0
      ? paramTribunais.flatMap((t) => t.split(","))
      : []
  );

  function toggle(code: string) {
    setSelected((prev) =>
      prev.includes(code) ? prev.filter((t) => t !== code) : [...prev, code]
    );
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (q) {
      const params = new URLSearchParams();
      params.set("q", q);
      selected.forEach((t) => params.append("tribunal", t));
      router.push(`/search?${params.toString()}`);
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="relative">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Pesquisar acórdãos, descritores, processos..."
          className="w-full rounded-xl border border-neutral-300 bg-white px-5 py-3.5 text-base shadow-sm outline-none transition placeholder:text-neutral-400 focus:border-neutral-500 focus:ring-2 focus:ring-neutral-200 dark:border-neutral-700 dark:bg-neutral-900 dark:placeholder:text-neutral-500 dark:focus:border-neutral-500 dark:focus:ring-neutral-800"
          autoFocus={autoFocus}
        />
        <button
          type="submit"
          className="absolute top-1/2 right-3 -translate-y-1/2 rounded-lg bg-neutral-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-neutral-700 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
        >
          Pesquisar
        </button>
      </div>

      {showTribunais && (
        <div className="mt-3 flex flex-wrap gap-2">
          {TRIBUNAIS.map((code) => (
            <label
              key={code}
              className={`flex cursor-pointer items-center gap-1.5 rounded-full border px-3 py-1 text-xs transition select-none ${
                selected.includes(code)
                  ? "border-neutral-900 bg-neutral-900 text-white dark:border-white dark:bg-white dark:text-neutral-900"
                  : "border-neutral-200 text-neutral-500 hover:border-neutral-400 dark:border-neutral-700 dark:text-neutral-400 dark:hover:border-neutral-500"
              }`}
            >
              <input
                type="checkbox"
                checked={selected.includes(code)}
                onChange={() => toggle(code)}
                className="hidden"
              />
              {code}
            </label>
          ))}
          {selected.length > 0 && (
            <button
              type="button"
              onClick={() => setSelected([])}
              className="text-xs text-neutral-400 hover:text-neutral-600 dark:hover:text-neutral-300"
            >
              Limpar
            </button>
          )}
        </div>
      )}
    </form>
  );
}
