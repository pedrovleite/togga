"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Citacao {
  id: number;
  processo: string;
  tribunal: string;
  data_sessao: string | null;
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
    <section className="mt-8">
      <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-neutral-400">
        <span className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
        Jurisprudência citada ({citacoes.length})
        <span className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
      </h2>
      <div className="mt-4 space-y-2">
        {citacoes.map((c) => (
          <div
            key={c.id}
            className="flex items-center justify-between rounded-lg border border-neutral-200 px-3 py-2 dark:border-neutral-800"
          >
            <div className="flex items-center gap-2">
              <span className="rounded bg-neutral-100 px-1.5 py-0.5 text-[11px] font-semibold text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
                {c.tribunal}
              </span>
              <Link
                href={`/acordao/${c.id}`}
                className="text-sm font-medium text-foreground hover:underline"
              >
                {c.processo}
              </Link>
            </div>
            <div className="flex items-center gap-2 text-xs text-neutral-400">
              {c.relator && <span>{c.relator}</span>}
              {c.data_sessao && (
                <span>{new Date(c.data_sessao).toLocaleDateString("pt-PT")}</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
