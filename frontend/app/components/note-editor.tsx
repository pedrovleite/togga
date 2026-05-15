"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useAuthMe } from "../lib/use-auth-me";
import { LoginCta, UpgradeCta } from "./upgrade-cta";

const API_URL = "/api";
const DEBOUNCE_MS = 1000;

type SaveStatus = "idle" | "saving" | "saved" | "failed";

const CORES = [
  { value: "amarelo", label: "Cor amarela", bg: "bg-amber-100 dark:bg-amber-900/40", border: "border-amber-300 dark:border-amber-700" },
  { value: "azul", label: "Cor azul", bg: "bg-blue-100 dark:bg-blue-900/40", border: "border-blue-300 dark:border-blue-700" },
  { value: "verde", label: "Cor verde", bg: "bg-green-100 dark:bg-green-900/40", border: "border-green-300 dark:border-green-700" },
  { value: "rosa", label: "Cor rosa", bg: "bg-pink-100 dark:bg-pink-900/40", border: "border-pink-300 dark:border-pink-700" },
];

export function NoteEditor({ acordaoId }: { acordaoId: string }) {
  const auth = useAuthMe();

  if (auth.isLoading) return null;
  if (auth.isAnonymous) return <LoginCta acordaoId={acordaoId} feature="note" />;
  if (auth.isFree) return <UpgradeCta feature="note" />;

  // Pro or Admin → render the actual editor
  return <NoteEditorInner acordaoId={acordaoId} />;
}

function NoteEditorInner({ acordaoId }: { acordaoId: string }) {
  const [texto, setTexto] = useState("");
  const [cor, setCor] = useState("amarelo");
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<SaveStatus>("idle");

  // Refs for state that we need to read inside listeners without recreating them
  const textoRef = useRef(texto);
  textoRef.current = texto;
  const corRef = useRef(cor);
  corRef.current = cor;
  const dirtyRef = useRef(false);
  const lastSavedRef = useRef<{ texto: string; cor: string } | null>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Load existing note
  useEffect(() => {
    fetch(`${API_URL}/pro/notes/acordao/${acordaoId}`, {
      credentials: "include",
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        const loadedTexto = data?.texto ?? "";
        const loadedCor = data?.cor ?? "amarelo";
        setTexto(loadedTexto);
        setCor(loadedCor);
        lastSavedRef.current = { texto: loadedTexto, cor: loadedCor };
        if (loadedTexto) setStatus("saved");
      })
      .catch(() => null)
      .finally(() => setLoading(false));
  }, [acordaoId]);

  const doSave = useCallback(
    async (t: string, c: string, opts?: { keepalive?: boolean }) => {
      setStatus("saving");
      try {
        const init: RequestInit = {
          credentials: "include",
          ...(opts?.keepalive ? { keepalive: true } : {}),
        };
        if (!t.trim()) {
          await fetch(`${API_URL}/pro/notes/acordao/${acordaoId}`, {
            ...init,
            method: "DELETE",
          });
        } else {
          await fetch(`${API_URL}/pro/notes/acordao/${acordaoId}`, {
            ...init,
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ texto: t, cor: c }),
          });
        }
        lastSavedRef.current = { texto: t, cor: c };
        dirtyRef.current = false;
        setStatus("saved");
      } catch {
        setStatus("failed");
      }
    },
    [acordaoId],
  );

  // Debounced save on text/cor change
  useEffect(() => {
    if (loading) return;
    const last = lastSavedRef.current;
    if (last && last.texto === texto && last.cor === cor) return;

    dirtyRef.current = true;
    setStatus("saving");

    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      doSave(texto, cor);
    }, DEBOUNCE_MS);

    return () => {
      if (debounceRef.current) {
        clearTimeout(debounceRef.current);
        debounceRef.current = null;
      }
    };
  }, [texto, cor, loading, doSave]);

  // Flush on tab close / hard navigation
  useEffect(() => {
    function flush() {
      if (!dirtyRef.current) return;
      if (debounceRef.current) {
        clearTimeout(debounceRef.current);
        debounceRef.current = null;
      }
      // Fire-and-forget keepalive request — survives the unload.
      doSave(textoRef.current, corRef.current, { keepalive: true });
    }
    window.addEventListener("beforeunload", flush);
    return () => window.removeEventListener("beforeunload", flush);
  }, [doSave]);

  // Immediate save on blur (don't wait for the debounce)
  const flushOnBlur = useCallback(() => {
    if (!dirtyRef.current) return;
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
      debounceRef.current = null;
    }
    doSave(textoRef.current, corRef.current);
  }, [doSave]);

  // Manual retry from the "Falhou" UI
  const retry = useCallback(() => {
    doSave(textoRef.current, corRef.current);
  }, [doSave]);

  if (loading) return null;

  const corStyle = CORES.find((c) => c.value === cor) || CORES[0];

  return (
    <section className={`mt-6 rounded-xl border p-4 ${corStyle.border} ${corStyle.bg}`}>
      <div className="flex items-center justify-between">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-neutral-500">
          Nota privada
        </h2>
        <div role="radiogroup" aria-label="Cor da nota" className="flex items-center gap-2">
          {CORES.map((c, i) => {
            const selected = cor === c.value;
            return (
              <button
                key={c.value}
                role="radio"
                aria-checked={selected}
                aria-label={c.label}
                tabIndex={selected ? 0 : -1}
                onClick={() => setCor(c.value)}
                onKeyDown={(e) => {
                  if (e.key === "ArrowRight" || e.key === "ArrowDown") {
                    e.preventDefault();
                    const next = CORES[(i + 1) % CORES.length];
                    setCor(next.value);
                    const sibling = e.currentTarget.parentElement?.children[(i + 1) % CORES.length] as HTMLElement | undefined;
                    sibling?.focus();
                  } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
                    e.preventDefault();
                    const prev = CORES[(i - 1 + CORES.length) % CORES.length];
                    setCor(prev.value);
                    const sibling = e.currentTarget.parentElement?.children[(i - 1 + CORES.length) % CORES.length] as HTMLElement | undefined;
                    sibling?.focus();
                  }
                }}
                className={`h-4 w-4 rounded-full border-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:focus-visible:ring-white ${c.bg} ${selected ? "ring-2 ring-neutral-400 ring-offset-1" : ""}`}
              />
            );
          })}
        </div>
      </div>
      <textarea
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        onBlur={flushOnBlur}
        placeholder="Escrever nota privada sobre este acórdão..."
        rows={3}
        className="mt-2 w-full resize-y rounded-lg border-0 bg-transparent p-0 text-sm leading-relaxed text-neutral-800 outline-none placeholder:text-neutral-500 focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-neutral-200 dark:placeholder:text-neutral-500 dark:focus-visible:ring-white"
      />
      <div
        className="flex items-center justify-end gap-2 text-xs text-neutral-500"
        role="status"
        aria-live="polite"
      >
        {status === "saving" && <span>A guardar…</span>}
        {status === "saved" && texto.trim() && <span>Guardado</span>}
        {status === "failed" && (
          <>
            <span className="text-red-600 dark:text-red-400">Falha ao guardar</span>
            <button
              onClick={retry}
              className="rounded font-medium text-neutral-700 underline hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-neutral-200 dark:focus-visible:ring-white"
            >
              Tentar de novo
            </button>
          </>
        )}
      </div>
    </section>
  );
}
