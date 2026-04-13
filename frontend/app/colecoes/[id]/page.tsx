"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Acordao {
  id: number;
  processo: string;
  tribunal: string;
  data_sessao: string | null;
  relator: string | null;
  sumario: string;
}

interface CollectionDetail {
  id: number;
  nome: string;
  descricao: string;
  acordaos: Acordao[];
}

export default function CollectionPage() {
  const { id } = useParams<{ id: string }>();
  const [collection, setCollection] = useState<CollectionDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_URL}/pro/collections/${id}`, { credentials: "include" })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setCollection(data))
      .catch(() => null)
      .finally(() => setLoading(false));
  }, [id]);

  async function removeAcordao(acordaoId: number) {
    await fetch(`${API_URL}/pro/collections/${id}/acordaos/${acordaoId}`, {
      method: "DELETE",
      credentials: "include",
    });
    setCollection((prev) =>
      prev ? { ...prev, acordaos: prev.acordaos.filter((a) => a.id !== acordaoId) } : null,
    );
  }

  if (loading) {
    return <div className="mx-auto max-w-2xl px-4 py-16 text-center text-neutral-500">A carregar...</div>;
  }

  if (!collection) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <p className="text-neutral-500">Coleção não encontrada.</p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <Link href="/colecoes" className="text-sm text-neutral-400 hover:text-foreground">
        ← Coleções
      </Link>
      <h1 className="mt-2 text-2xl font-bold">{collection.nome}</h1>
      {collection.descricao && (
        <p className="mt-1 text-sm text-neutral-500">{collection.descricao}</p>
      )}
      <p className="mt-1 text-xs text-neutral-400">
        {collection.acordaos.length} acórdão{collection.acordaos.length !== 1 ? "s" : ""}
      </p>

      {collection.acordaos.length === 0 ? (
        <p className="mt-8 text-neutral-500">Esta coleção está vazia.</p>
      ) : (
        <div className="mt-6 space-y-3">
          {collection.acordaos.map((a) => (
            <div
              key={a.id}
              className="flex items-start justify-between rounded-lg border border-neutral-200 px-4 py-3 dark:border-neutral-800"
            >
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-neutral-100 px-1.5 py-0.5 text-[11px] font-semibold text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
                    {a.tribunal}
                  </span>
                  <Link
                    href={`/acordao/${a.id}`}
                    className="text-sm font-medium text-foreground hover:underline"
                  >
                    {a.processo}
                  </Link>
                  {a.data_sessao && (
                    <span className="text-xs text-neutral-400">
                      {new Date(a.data_sessao).toLocaleDateString("pt-PT")}
                    </span>
                  )}
                </div>
                {a.relator && (
                  <p className="mt-0.5 text-xs text-neutral-500">
                    Relator: {a.relator}
                  </p>
                )}
                {a.sumario && (
                  <p className="mt-1 line-clamp-2 text-xs text-neutral-400">
                    {a.sumario}
                  </p>
                )}
              </div>
              <button
                onClick={() => removeAcordao(a.id)}
                className="ml-3 mt-1 shrink-0 text-neutral-300 transition hover:text-red-500 dark:text-neutral-600"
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
