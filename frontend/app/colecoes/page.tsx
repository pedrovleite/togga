"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ConfirmModal } from "../components/confirm-modal";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Collection {
  id: number;
  nome: string;
  descricao: string;
  total: number;
  criado_em: string | null;
}

export default function ColecoesPage() {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [deleteId, setDeleteId] = useState<number | null>(null);

  useEffect(() => {
    fetch(`${API_URL}/pro/collections`, { credentials: "include" })
      .then((res) => {
        if (res.status === 401) { setError("auth"); return []; }
        if (!res.ok) throw new Error();
        return res.json();
      })
      .then((data) => setCollections(data))
      .catch(() => setError("Erro ao carregar"))
      .finally(() => setLoading(false));
  }, []);

  async function deleteCollection(id: number) {
    setDeleteId(null);
    await fetch(`${API_URL}/pro/collections/${id}`, {
      method: "DELETE",
      credentials: "include",
    });
    setCollections((prev) => prev.filter((c) => c.id !== id));
  }

  if (loading) {
    return <div className="mx-auto max-w-2xl px-4 py-16 text-center text-neutral-500">A carregar...</div>;
  }

  if (error === "auth") {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h1 className="text-2xl font-bold">Coleções</h1>
        <p className="mt-4 text-neutral-500">
          <Link href="/auth/login" className="underline">Entre na sua conta</Link> para ver as suas coleções.
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <h1 className="text-2xl font-bold">Coleções</h1>

      {collections.length === 0 ? (
        <p className="mt-8 text-neutral-500">
          Ainda não tem coleções. Guarde acórdãos a partir da página de cada acórdão.
        </p>
      ) : (
        <div className="mt-6 space-y-3">
          {collections.map((c) => (
            <div
              key={c.id}
              className="flex items-center justify-between rounded-lg border border-neutral-200 px-4 py-3 transition hover:border-neutral-300 dark:border-neutral-800 dark:hover:border-neutral-700"
            >
              <div className="min-w-0 flex-1">
                <Link
                  href={`/colecoes/${c.id}`}
                  className="text-sm font-medium text-foreground hover:underline break-all"
                >
                  {c.nome}
                </Link>
                <p className="mt-0.5 text-xs text-neutral-400">
                  {c.total} acórdão{c.total !== 1 ? "s" : ""}
                  {c.descricao && ` · ${c.descricao}`}
                </p>
              </div>
              <button
                onClick={() => setDeleteId(c.id)}
                className="ml-3 shrink-0 text-neutral-300 transition hover:text-red-500 dark:text-neutral-600"
                title="Apagar"
              >
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </div>
          ))}
        </div>
      )}

      <ConfirmModal
        open={deleteId !== null}
        title="Apagar coleção"
        message="Tem a certeza que quer apagar esta coleção? Os acórdãos não serão afetados."
        confirmLabel="Apagar"
        danger
        onConfirm={() => deleteId !== null && deleteCollection(deleteId)}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
}
