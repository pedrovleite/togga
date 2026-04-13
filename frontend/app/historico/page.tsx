"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ConfirmModal } from "../components/confirm-modal";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface HistoryEntry {
  id: number;
  query: string;
  filtros: Record<string, unknown>;
  total_resultados: number | null;
  criado_em: string | null;
}

export default function HistoricoPage() {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showClear, setShowClear] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/search/history`, { credentials: "include" })
      .then((res) => {
        if (res.status === 401) {
          setError("auth");
          return [];
        }
        if (!res.ok) throw new Error();
        return res.json();
      })
      .then((data) => setEntries(data))
      .catch(() => setError("Erro ao carregar histórico"))
      .finally(() => setLoading(false));
  }, []);

  async function deleteEntry(id: number) {
    await fetch(`${API_URL}/search/history/${id}`, {
      method: "DELETE",
      credentials: "include",
    });
    setEntries((prev) => prev.filter((e) => e.id !== id));
  }

  async function clearAll() {
    setShowClear(false);
    await fetch(`${API_URL}/search/history`, {
      method: "DELETE",
      credentials: "include",
    });
    setEntries([]);
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center text-neutral-500">
        A carregar...
      </div>
    );
  }

  if (error === "auth") {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h1 className="text-2xl font-bold">Histórico de pesquisa</h1>
        <p className="mt-4 text-neutral-500">
          <Link href="/auth/login" className="underline">
            Entre na sua conta
          </Link>{" "}
          para ver o histórico de pesquisa.
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Histórico de pesquisa</h1>
        {entries.length > 0 && (
          <button
            onClick={() => setShowClear(true)}
            className="text-xs text-neutral-400 hover:text-red-500 transition"
          >
            Limpar tudo
          </button>
        )}
      </div>

      <ConfirmModal
        open={showClear}
        title="Limpar histórico"
        message="Tem a certeza que quer apagar todo o histórico de pesquisa? Esta ação não pode ser revertida."
        confirmLabel="Limpar tudo"
        danger
        onConfirm={clearAll}
        onCancel={() => setShowClear(false)}
      />

      {entries.length === 0 ? (
        <p className="mt-8 text-neutral-500">
          Ainda não tem pesquisas no histórico.
        </p>
      ) : (
        <div className="mt-6 space-y-2">
          {entries.map((entry) => (
            <div
              key={entry.id}
              className="flex items-center justify-between rounded-lg border border-neutral-200 px-4 py-3 transition hover:border-neutral-300 dark:border-neutral-800 dark:hover:border-neutral-700"
            >
              <div className="min-w-0 flex-1">
                <Link
                  href={`/search?q=${encodeURIComponent(entry.query)}`}
                  className="text-sm font-medium text-foreground hover:underline"
                >
                  {entry.query}
                </Link>
                <div className="mt-0.5 flex items-center gap-2 text-xs text-neutral-400">
                  {entry.total_resultados !== null && (
                    <span>{entry.total_resultados} resultados</span>
                  )}
                  {entry.criado_em && (
                    <span>
                      {new Date(entry.criado_em).toLocaleDateString("pt-PT", {
                        day: "numeric",
                        month: "short",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </span>
                  )}
                </div>
              </div>
              <button
                onClick={() => deleteEntry(entry.id)}
                className="ml-3 shrink-0 text-neutral-300 transition hover:text-red-500 dark:text-neutral-600"
                title="Remover"
              >
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
