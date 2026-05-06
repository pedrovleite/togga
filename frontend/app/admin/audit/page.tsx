"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const API_URL = "/api";

interface AuditEntry {
  id: number;
  admin_id: number | null;
  admin_email: string | null;
  acao: string;
  alvo_user_id: number | null;
  alvo_email: string | null;
  detalhes: Record<string, unknown> | null;
  criado_em: string;
}

export default function AdminAuditPage() {
  const router = useRouter();
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [authChecked, setAuthChecked] = useState(false);
  const [allowed, setAllowed] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/auth/me`, { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data?.is_admin) {
          router.replace("/");
        } else {
          setAllowed(true);
        }
      })
      .finally(() => setAuthChecked(true));
  }, [router]);

  useEffect(() => {
    if (!allowed) return;
    fetch(`${API_URL}/admin/audit?limit=100`, { credentials: "include" })
      .then((r) => r.json())
      .then(setEntries)
      .finally(() => setLoading(false));
  }, [allowed]);

  if (!authChecked || !allowed) {
    return <div className="mx-auto max-w-5xl px-4 py-16 text-center text-neutral-500">A carregar...</div>;
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Auditoria</h1>
        <Link
          href="/admin"
          className="text-sm text-neutral-500 hover:text-foreground"
        >
          ← Voltar
        </Link>
      </div>

      {loading ? (
        <p className="mt-8 text-center text-neutral-400">A carregar...</p>
      ) : entries.length === 0 ? (
        <p className="mt-8 text-center text-neutral-400">Sem registos de auditoria.</p>
      ) : (
        <div className="mt-6 space-y-2">
          {entries.map((e) => (
            <div
              key={e.id}
              className="rounded-lg border border-neutral-200 px-4 py-3 dark:border-neutral-800"
            >
              <div className="flex items-baseline justify-between">
                <div className="text-sm">
                  {e.admin_id === null ? (
                    <span className="rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-bold text-blue-700 dark:bg-blue-900 dark:text-blue-300">
                      SISTEMA
                    </span>
                  ) : (
                    <span className="font-mono text-xs text-neutral-500">{e.admin_email || `#${e.admin_id}`}</span>
                  )}
                  {" "}
                  <span className="font-medium">{actionLabel(e.acao)}</span>
                  {e.alvo_email && (
                    <>
                      {" "}
                      <span className="font-mono text-xs text-neutral-500">{e.alvo_email}</span>
                    </>
                  )}
                </div>
                <span className="text-xs text-neutral-400">
                  {new Date(e.criado_em).toLocaleString("pt-PT")}
                </span>
              </div>
              {e.detalhes && Object.keys(e.detalhes).length > 0 && (
                <pre className="mt-2 overflow-x-auto rounded bg-neutral-50 p-2 text-xs text-neutral-600 dark:bg-neutral-900 dark:text-neutral-400">
                  {JSON.stringify(e.detalhes, null, 2)}
                </pre>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function actionLabel(acao: string): string {
  switch (acao) {
    case "create_user": return "criou";
    case "update_user": return "atualizou";
    case "delete_user": return "apagou";
    case "system_overnight_crawl": return "backfill noturno";
    case "system_daily_update": return "update diário";
    case "system_backup": return "backup da DB";
    case "system_meili_reindex": return "reindexou Meilisearch";
    default: return acao;
  }
}
