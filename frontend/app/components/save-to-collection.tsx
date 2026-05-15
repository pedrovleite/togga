"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuthMe } from "../lib/use-auth-me";
import { Overlay, OverlayClose, OverlayContent, OverlayTrigger } from "./overlay";
import { LoginCta, UpgradeCta } from "./upgrade-cta";

const API_URL = "/api";

interface Collection {
  id: number;
  nome: string;
  total: number;
}

export function SaveToCollection({ acordaoId }: { acordaoId: string }) {
  const auth = useAuthMe();
  const [open, setOpen] = useState(false);

  // Trigger is neutral, so render it always (no flash of wrong content).
  // Overlay panel only opens on click — by then auth is resolved.
  const canUse = auth.isPro || auth.isAdmin;

  return (
    <Overlay open={open} onOpenChange={setOpen}>
      <OverlayTrigger asChild>
        <button
          aria-label="Guardar este acórdão numa coleção"
          className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border border-neutral-300 bg-white text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700 dark:focus-visible:ring-white h-11 w-11 sm:h-auto sm:w-auto sm:px-4 sm:py-2"
        >
          <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" />
          </svg>
          <span className="hidden sm:inline">Guardar</span>
        </button>
      </OverlayTrigger>

      <OverlayContent title="Guardar em coleção">
        {auth.isLoading ? (
          <p className="mt-3 text-xs text-neutral-500">A carregar…</p>
        ) : canUse ? (
          <SaveToCollectionInner acordaoId={acordaoId} setOpen={setOpen} />
        ) : auth.isAnonymous ? (
          <LoginCta acordaoId={acordaoId} feature="collection" variant="embedded" />
        ) : (
          <UpgradeCta feature="collection" variant="embedded" />
        )}

        <OverlayClose asChild>
          <button className="mt-3 w-full text-center text-xs text-neutral-500 hover:text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 rounded py-1 dark:text-neutral-300 dark:hover:text-white dark:focus-visible:ring-white">
            Fechar
          </button>
        </OverlayClose>
      </OverlayContent>
    </Overlay>
  );
}

function SaveToCollectionInner({
  acordaoId,
  setOpen,
}: {
  acordaoId: string;
  setOpen: (v: boolean) => void;
}) {
  const [collections, setCollections] = useState<Collection[]>([]);
  const [loading, setLoading] = useState(false);
  const [newName, setNewName] = useState("");
  const [message, setMessage] = useState("");

  const loadCollections = useCallback(async () => {
    try {
      const res = await fetch(`${API_URL}/pro/collections`, {
        credentials: "include",
      });
      if (res.ok) {
        setCollections(await res.json());
      }
    } catch {
      // silent
    }
  }, []);

  useEffect(() => {
    loadCollections();
  }, [loadCollections]);

  async function addTo(collectionId: number) {
    setLoading(true);
    try {
      await fetch(
        `${API_URL}/pro/collections/${collectionId}/acordaos/${acordaoId}`,
        { method: "POST", credentials: "include" },
      );
      setMessage("Adicionado!");
      setTimeout(() => { setMessage(""); setOpen(false); }, 1000);
      loadCollections();
    } catch {
      setMessage("Erro");
    } finally {
      setLoading(false);
    }
  }

  async function createAndAdd() {
    if (!newName.trim()) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/pro/collections`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ nome: newName.trim().slice(0, 200) }),
      });
      if (res.ok) {
        const col = await res.json();
        setNewName("");
        await addTo(col.id);
      } else {
        setMessage("Erro ao criar");
      }
    } catch {
      setMessage("Erro de ligação");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      {message && (
        <p className="mt-2 text-xs font-medium text-green-600 dark:text-green-400" role="status">
          {message}
        </p>
      )}

      {collections.length > 0 && (
        <div className="mt-3 max-h-40 space-y-1 overflow-y-auto">
          {collections.map((c) => (
            <button
              key={c.id}
              onClick={() => addTo(c.id)}
              disabled={loading}
              className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm transition hover:bg-neutral-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 disabled:opacity-50 dark:hover:bg-neutral-800 dark:focus-visible:ring-white"
            >
              <span className="truncate">{c.nome}</span>
              <span className="ml-2 shrink-0 text-xs text-neutral-500">
                {c.total}
              </span>
            </button>
          ))}
        </div>
      )}

      <div className="mt-3 space-y-2">
        <label className="sr-only" htmlFor="new-collection-name">Nome da nova coleção</label>
        <input
          id="new-collection-name"
          type="text"
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && createAndAdd()}
          placeholder="Nome da nova coleção..."
          maxLength={200}
          className="w-full rounded-lg border border-neutral-200 px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 focus:border-neutral-400 dark:border-neutral-700 dark:bg-neutral-800 dark:focus-visible:ring-white"
        />
        <button
          onClick={createAndAdd}
          disabled={loading || !newName.trim()}
          className="w-full rounded-lg bg-neutral-900 py-2 text-sm font-medium text-white transition hover:bg-neutral-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:focus-visible:ring-white"
        >
          Criar e adicionar
        </button>
      </div>
    </>
  );
}
