"use client";

import { useCallback, useState } from "react";
import type { AcordaoDetail } from "../lib/api";

const TRIBUNAL_NOMES: Record<string, string> = {
  STJ: "Supremo Tribunal de Justiça",
  STA: "Supremo Tribunal Administrativo",
  TC: "Tribunal Constitucional",
  TCON: "Tribunal dos Conflitos",
  TRL: "Tribunal da Relação de Lisboa",
  TRP: "Tribunal da Relação do Porto",
  TRC: "Tribunal da Relação de Coimbra",
  TRG: "Tribunal da Relação de Guimarães",
  TRE: "Tribunal da Relação de Évora",
  TCAS: "Tribunal Central Administrativo Sul",
  TCAN: "Tribunal Central Administrativo Norte",
};

function formatDateLong(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString("pt-PT", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

function generateNP405(a: AcordaoDetail): string {
  const tribunal = TRIBUNAL_NOMES[a.tribunal] || a.tribunal_nome;
  const date = a.data_sessao ? formatDateLong(a.data_sessao) : "s.d.";
  let cite = `PORTUGAL. ${tribunal} — Acórdão de ${date}, Processo n.º ${a.processo}.`;
  if (a.relator) cite += ` Relator: ${a.relator}.`;
  if (a.url_original) cite += ` Disponível em <${a.url_original}>.`;
  return cite;
}

function generateAPA(a: AcordaoDetail): string {
  const tribunal = TRIBUNAL_NOMES[a.tribunal] || a.tribunal_nome;
  const date = a.data_sessao ? formatDateLong(a.data_sessao) : "s.d.";
  let cite = `Acórdão do ${tribunal}, Proc. ${a.processo} (${date}).`;
  if (a.relator) cite += ` Relator: ${a.relator}.`;
  if (a.url_original) cite += ` ${a.url_original}`;
  return cite;
}

type Format = "np405" | "apa";

export function CiteButton({ acordao }: { acordao: AcordaoDetail }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState<Format | null>(null);

  const copy = useCallback(
    async (format: Format) => {
      const text =
        format === "np405"
          ? generateNP405(acordao)
          : generateAPA(acordao);
      await navigator.clipboard.writeText(text);
      setCopied(format);
      setTimeout(() => setCopied(null), 2000);
    },
    [acordao],
  );

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-4 py-2 text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700"
      >
        <svg
          className="h-4 w-4"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3"
          />
        </svg>
        Citar
      </button>

      {open && (
        <div className="fixed inset-x-4 top-auto z-50 mt-2 max-w-lg rounded-xl border border-neutral-200 bg-white p-4 shadow-lg sm:absolute sm:inset-x-auto sm:right-0 sm:w-96 dark:border-neutral-700 dark:bg-neutral-900">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-neutral-400">
            Copiar citação
          </h3>

          <div className="mt-3 space-y-3">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-neutral-500">
                  NP 405
                </span>
                <button
                  onClick={() => copy("np405")}
                  className="text-xs font-medium text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  {copied === "np405" ? "Copiado!" : "Copiar"}
                </button>
              </div>
              <p className="mt-1 break-all rounded bg-neutral-50 p-2 text-xs leading-relaxed text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
                {generateNP405(acordao)}
              </p>
            </div>

            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-neutral-500">
                  APA
                </span>
                <button
                  onClick={() => copy("apa")}
                  className="text-xs font-medium text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  {copied === "apa" ? "Copiado!" : "Copiar"}
                </button>
              </div>
              <p className="mt-1 break-all rounded bg-neutral-50 p-2 text-xs leading-relaxed text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
                {generateAPA(acordao)}
              </p>
            </div>
          </div>

          <button
            onClick={() => setOpen(false)}
            className="mt-3 w-full text-center text-xs text-neutral-400 hover:text-neutral-600"
          >
            Fechar
          </button>
        </div>
      )}
    </div>
  );
}
