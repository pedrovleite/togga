"use client";

import { useState } from "react";
import { DescritorBadge } from "./descritor-badge";

// Cap defensivo para a cauda do corpus (p95 = 10 descritores, máx = 89):
// até 20 mostram-se todos; acima disso o resto fica atrás de um "+N".
const VISIBLE_CAP = 20;

export function DescritoresList({ descritores }: { descritores: string[] }) {
  const [expanded, setExpanded] = useState(false);

  if (descritores.length === 0) return null;

  const visible = expanded ? descritores : descritores.slice(0, VISIBLE_CAP);
  const hidden = descritores.length - visible.length;

  return (
    <div className="mt-2 flex flex-wrap gap-1">
      {visible.map((d) => (
        <DescritorBadge key={d} nome={d} />
      ))}
      {hidden > 0 && (
        <button
          type="button"
          onClick={() => setExpanded(true)}
          title={`Mostrar os ${hidden} descritores restantes`}
          className="inline-block rounded-full border border-neutral-200 px-2.5 py-0.5 text-xs font-medium text-neutral-500 transition hover:border-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:border-neutral-700 dark:text-neutral-400 dark:hover:border-neutral-500 dark:focus-visible:ring-white"
        >
          +{hidden}
        </button>
      )}
    </div>
  );
}
