"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { formatDataSessaoShort } from "../lib/format-date";

const API_URL = "/api";

interface Citacao {
  id: number;
  processo: string;
  tribunal: string;
  data_sessao: string | null;
  data_sessao_precisao?: "exact" | "year_only";
  relator: string | null;
}

export function CitacoesCruzadas({ acordaoId }: { acordaoId: string }) {
  const [citacoes, setCitacoes] = useState<Citacao[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_URL}/acordaos/${acordaoId}/citacoes`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setCitacoes(data))
      .catch(() => null)
      .finally(() => setLoading(false));
  }, [acordaoId]);

  if (loading || citacoes.length === 0) return null;

  return (
    <section className="mt-8" aria-labelledby="heading-citacoes-cruzadas">
      <h2 id="heading-citacoes-cruzadas" className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-neutral-500">
        <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
        Jurisprudência citada ({citacoes.length})
        <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
      </h2>
      <div className="mt-4 space-y-2">
        {citacoes.map((c) => (
          <div
            key={c.id}
            className="flex flex-col gap-1 rounded-lg border border-neutral-200 px-3 py-2 sm:flex-row sm:items-center sm:justify-between sm:gap-2 dark:border-neutral-800"
          >
            <div className="flex min-w-0 items-center gap-2">
              <span className="shrink-0 rounded bg-neutral-100 px-1.5 py-0.5 text-[11px] font-semibold text-neutral-600 dark:bg-neutral-800 dark:text-neutral-300">
                {c.tribunal}
              </span>
              <Link
                href={`/acordao/${c.id}`}
                className="truncate rounded text-sm font-medium text-foreground hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:focus-visible:ring-white"
              >
                {c.processo}
              </Link>
            </div>
            <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-neutral-500 dark:text-neutral-300">
              {c.relator && <span className="truncate">{c.relator}</span>}
              {c.data_sessao && (
                <span className="shrink-0">{formatDataSessaoShort(c.data_sessao, c.data_sessao_precisao)}</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
