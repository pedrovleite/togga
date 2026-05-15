"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuthMe } from "../lib/use-auth-me";
import { LoginCta, UpgradeCta } from "./upgrade-cta";

const API_URL = "/api";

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
  const [saved, setSaved] = useState(true);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  // Load existing note
  useEffect(() => {
    fetch(`${API_URL}/pro/notes/acordao/${acordaoId}`, {
      credentials: "include",
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) {
          setTexto(data.texto || "");
          setCor(data.cor || "amarelo");
        }
      })
      .catch(() => null)
      .finally(() => setLoading(false));
  }, [acordaoId]);

  const save = useCallback(async () => {
    if (!texto.trim()) {
      // Delete note if empty
      await fetch(`${API_URL}/pro/notes/acordao/${acordaoId}`, {
        method: "DELETE",
        credentials: "include",
      });
      setSaved(true);
      return;
    }

    setSaving(true);
    try {
      await fetch(`${API_URL}/pro/notes/acordao/${acordaoId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ texto, cor }),
      });
      setSaved(true);
    } catch {
      // silent
    } finally {
      setSaving(false);
    }
  }, [acordaoId, texto, cor]);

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
                onClick={() => { setCor(c.value); setSaved(false); }}
                onKeyDown={(e) => {
                  if (e.key === "ArrowRight" || e.key === "ArrowDown") {
                    e.preventDefault();
                    const next = CORES[(i + 1) % CORES.length];
                    setCor(next.value);
                    setSaved(false);
                    const sibling = e.currentTarget.parentElement?.children[(i + 1) % CORES.length] as HTMLElement | undefined;
                    sibling?.focus();
                  } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
                    e.preventDefault();
                    const prev = CORES[(i - 1 + CORES.length) % CORES.length];
                    setCor(prev.value);
                    setSaved(false);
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
        onChange={(e) => { setTexto(e.target.value); setSaved(false); }}
        onBlur={save}
        placeholder="Escrever nota privada sobre este acórdão..."
        rows={3}
        className="mt-2 w-full resize-y rounded-lg border-0 bg-transparent p-0 text-sm leading-relaxed text-neutral-800 outline-none placeholder:text-neutral-500 focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-neutral-200 dark:placeholder:text-neutral-500 dark:focus-visible:ring-white"
      />
      <div className="flex items-center justify-end gap-2 text-xs text-neutral-500">
        {saving && <span>A guardar...</span>}
        {saved && texto.trim() && !saving && <span>Guardado</span>}
        {!saved && !saving && (
          <button
            onClick={save}
            className="rounded font-medium text-neutral-600 hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-neutral-300 dark:focus-visible:ring-white"
          >
            Guardar
          </button>
        )}
      </div>
    </section>
  );
}
