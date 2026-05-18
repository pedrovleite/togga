"use client";

import { useCallback, useState } from "react";
import type { AcordaoDetail } from "../lib/api";
import { formatDataSessaoLong } from "../lib/format-date";
import { Overlay, OverlayClose, OverlayContent, OverlayTrigger } from "./overlay";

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

function generateNP405(a: AcordaoDetail): string {
  const tribunal = TRIBUNAL_NOMES[a.tribunal] || a.tribunal_nome;
  // Citation legal-style: "X de mês de Y" se exact, só ano se year_only,
  // "s.d." se sem data.
  const date = formatDataSessaoLong(a.data_sessao, a.data_sessao_precisao) ?? "s.d.";
  let cite = `PORTUGAL. ${tribunal} — Acórdão de ${date}, Processo n.º ${a.processo}.`;
  if (a.relator) cite += ` Relator: ${a.relator}.`;
  if (a.url_original) cite += ` Disponível em <${a.url_original}>.`;
  return cite;
}

function generateAPA(a: AcordaoDetail): string {
  const tribunal = TRIBUNAL_NOMES[a.tribunal] || a.tribunal_nome;
  const date = formatDataSessaoLong(a.data_sessao, a.data_sessao_precisao) ?? "s.d.";
  let cite = `Acórdão do ${tribunal}, Proc. ${a.processo} (${date}).`;
  if (a.relator) cite += ` Relator: ${a.relator}.`;
  if (a.url_original) cite += ` ${a.url_original}`;
  return cite;
}

type Format = "np405" | "apa";

export function CiteButton({ acordao }: { acordao: AcordaoDetail }) {
  const [copied, setCopied] = useState<Format | null>(null);

  const copy = useCallback(
    async (format: Format) => {
      const text =
        format === "np405" ? generateNP405(acordao) : generateAPA(acordao);
      await navigator.clipboard.writeText(text);
      setCopied(format);
      setTimeout(() => setCopied(null), 2000);
    },
    [acordao],
  );

  return (
    <Overlay>
      <OverlayTrigger asChild>
        <button
          aria-label="Citar este acórdão"
          className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border border-neutral-300 bg-white text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700 dark:focus-visible:ring-white h-11 w-11 sm:h-auto sm:w-auto sm:px-4 sm:py-2"
        >
          <svg
            className="h-4 w-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3"
            />
          </svg>
          <span className="hidden sm:inline">Citar</span>
        </button>
      </OverlayTrigger>

      <OverlayContent title="Copiar citação">
        <div className="mt-3 space-y-3">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-neutral-500">
                NP 405
              </span>
              <button
                onClick={() => copy("np405")}
                className="text-xs font-medium text-neutral-600 hover:text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 rounded dark:text-neutral-300 dark:hover:text-white dark:focus-visible:ring-white"
              >
                {copied === "np405" ? "Copiado!" : "Copiar"}
              </button>
            </div>
            <p className="mt-1 break-words rounded bg-neutral-50 p-2 text-xs leading-relaxed text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300">
              {generateNP405(acordao)}
            </p>
          </div>

          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-neutral-500">APA</span>
              <button
                onClick={() => copy("apa")}
                className="text-xs font-medium text-neutral-600 hover:text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 rounded dark:text-neutral-300 dark:hover:text-white dark:focus-visible:ring-white"
              >
                {copied === "apa" ? "Copiado!" : "Copiar"}
              </button>
            </div>
            <p className="mt-1 break-words rounded bg-neutral-50 p-2 text-xs leading-relaxed text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300">
              {generateAPA(acordao)}
            </p>
          </div>
        </div>

        <OverlayClose asChild>
          <button className="mt-3 w-full text-center text-xs text-neutral-500 hover:text-neutral-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 rounded py-1 dark:text-neutral-300 dark:hover:text-white dark:focus-visible:ring-white">
            Fechar
          </button>
        </OverlayClose>
      </OverlayContent>
    </Overlay>
  );
}
