"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

const API_URL = "/api";

interface TribunalRunStats {
  started_at: string | null;
  finished_at: string | null;
  inserts_new: number;
  updates_changed: number;
  updates_noop: number;
  skipped_url_collision: number;
  finish_reason: string | null;
}

interface TribunalStatus {
  tribunal: string;
  db_count: number;
  index_estimate: number;
  coverage_pct: number;
  last_start: number | null;
  last_run_started_at: string | null;
  last_run_finished_at: string | null;
  last_completed_full_pass_at: string | null;
  cursor_age_min: number | null;
  running_now: boolean;
  source_breakdown: Record<string, number> | null;
  last_run_stats: TribunalRunStats | null;
  mode: "delta" | "backfill";
  cursor_start: number | null;
}

interface CrawlerStatus {
  total_db: number;
  total_index_estimate: number;
  overall_coverage_pct: number;
  tribunais: TribunalStatus[];
  recent_watchdog_kills_24h: number;
  recent_errors_24h: string[];
  last_overnight_log_mtime: string | null;
  last_overnight_log_size_bytes: number | null;
  delta_only_enabled: boolean;
}

function fmtDate(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString("pt-PT", { dateStyle: "short", timeStyle: "short" });
}

function fmtAge(min: number | null): string {
  if (min == null) return "—";
  if (min < 60) return `${min}m`;
  if (min < 1440) return `${Math.floor(min / 60)}h${min % 60}m`;
  return `${Math.floor(min / 1440)}d`;
}

export default function CrawlerStatusPage() {
  const router = useRouter();
  const [authChecked, setAuthChecked] = useState(false);
  const [allowed, setAllowed] = useState(false);
  const [data, setData] = useState<CrawlerStatus | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_URL}/auth/me`, { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (!d?.is_admin) {
          router.replace("/");
        } else {
          setAllowed(true);
        }
      })
      .finally(() => setAuthChecked(true));
  }, [router]);

  const load = useCallback(() => {
    if (!allowed) return;
    fetch(`${API_URL}/admin/crawler-status`, { credentials: "include" })
      .then(async (r) => {
        if (!r.ok) throw new Error(`${r.status}: ${await r.text()}`);
        return r.json();
      })
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [allowed]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!autoRefresh) return;
    const t = setInterval(load, 30_000);
    return () => clearInterval(t);
  }, [autoRefresh, load]);

  if (!authChecked || !allowed) {
    return <div className="mx-auto max-w-5xl px-4 py-16 text-center text-neutral-500">A carregar...</div>;
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Crawler status</h1>
        <Link
          href="/admin"
          className="text-sm text-neutral-500 hover:text-foreground"
        >
          ← Voltar
        </Link>
      </div>

      <div className="mt-4 flex items-center gap-4 text-sm">
        <button
          onClick={load}
          className="rounded-md border border-neutral-300 px-3 py-1 hover:bg-neutral-100 dark:border-neutral-700 dark:hover:bg-neutral-800"
        >
          Refresh
        </button>
        <label className="flex items-center gap-2 text-neutral-500">
          <input
            type="checkbox"
            checked={autoRefresh}
            onChange={(e) => setAutoRefresh(e.target.checked)}
          />
          Auto-refresh 30s
        </label>
      </div>

      {error && (
        <p className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-950/50">
          {error}
        </p>
      )}

      {data && !data.delta_only_enabled && (
        <div
          role="alert"
          className="mt-4 rounded-md border-2 border-red-500 bg-red-50 p-3 text-sm text-red-800 dark:border-red-500 dark:bg-red-950/40 dark:text-red-200"
        >
          <strong>⚠️ Delta-only mode disabled</strong> — todos os spiders em
          backfill clássico (re-scan completo). Reverter com{" "}
          <code className="rounded bg-red-100 px-1 py-0.5 font-mono text-xs dark:bg-red-900/60">
            sudo /opt/togga/scripts/enable-delta-only.sh
          </code>
          .
        </div>
      )}

      {data && (
        <>
          <section className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-neutral-200 bg-neutral-50/50 p-4 dark:border-neutral-800 dark:bg-neutral-900/50">
              <p className="text-xs uppercase tracking-wider text-neutral-400">Acórdãos na DB</p>
              <p className="mt-1 text-2xl font-bold">{data.total_db.toLocaleString("pt-PT")}</p>
            </div>
            <div className="rounded-xl border border-neutral-200 bg-neutral-50/50 p-4 dark:border-neutral-800 dark:bg-neutral-900/50">
              <p className="text-xs uppercase tracking-wider text-neutral-400">Universo DGSI estimado</p>
              <p className="mt-1 text-2xl font-bold">{data.total_index_estimate.toLocaleString("pt-PT")}</p>
            </div>
            <div className="rounded-xl border border-neutral-200 bg-neutral-50/50 p-4 dark:border-neutral-800 dark:bg-neutral-900/50">
              <p className="text-xs uppercase tracking-wider text-neutral-400">Cobertura</p>
              <p className="mt-1 text-2xl font-bold">{data.overall_coverage_pct.toFixed(1)}%</p>
            </div>
            <div className="rounded-xl border border-neutral-200 bg-neutral-50/50 p-4 dark:border-neutral-800 dark:bg-neutral-900/50">
              <p className="text-xs uppercase tracking-wider text-neutral-400">Watchdog kills (hoje)</p>
              <p className="mt-1 text-2xl font-bold">{data.recent_watchdog_kills_24h}</p>
            </div>
          </section>

          <section className="mt-8">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400">
              Por tribunal
            </h2>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="border-b border-neutral-200 text-left text-xs uppercase tracking-wider text-neutral-500 dark:border-neutral-800">
                    <th className="py-2 pr-2">Tribunal</th>
                    <th className="py-2 pr-2 text-right">DB</th>
                    <th className="py-2 pr-2 text-right">Índice DGSI</th>
                    <th className="py-2 pr-2 text-right">Cobertura</th>
                    <th className="py-2 pr-2 text-right">Cursor</th>
                    <th className="py-2 pr-2">Modo</th>
                    <th className="py-2 pr-2 text-right" title="Inserts novos da última run (trabalho útil)">Novos</th>
                    <th className="py-2 pr-2 text-right" title="UPDATEs no-op da última run (trabalho desperdiçado)">Inúteis</th>
                    <th className="py-2 pr-2">Last run</th>
                    <th className="py-2 pr-2">Full pass</th>
                    <th className="py-2 pr-2 text-right">Cursor age</th>
                    <th className="py-2 pr-2">Estado</th>
                  </tr>
                </thead>
                <tbody>
                  {data.tribunais.map((t) => (
                    <tr
                      key={t.tribunal}
                      className="border-b border-neutral-100 dark:border-neutral-900"
                    >
                      <td className="py-2 pr-2 font-semibold">
                        {t.tribunal}
                        {t.source_breakdown && (
                          <div className="text-[10px] font-normal text-neutral-500">
                            {Object.entries(t.source_breakdown)
                              .map(([s, n]) => `${s}: ${n.toLocaleString("pt-PT")}`)
                              .join(" · ")}
                          </div>
                        )}
                      </td>
                      <td className="py-2 pr-2 text-right tabular-nums">{t.db_count.toLocaleString("pt-PT")}</td>
                      <td className="py-2 pr-2 text-right tabular-nums text-neutral-500">{t.index_estimate.toLocaleString("pt-PT")}</td>
                      <td className="py-2 pr-2 text-right tabular-nums">
                        <span className={t.coverage_pct >= 80 ? "font-semibold text-green-600 dark:text-green-400" : t.coverage_pct >= 30 ? "text-amber-600 dark:text-amber-400" : "text-red-600 dark:text-red-400"}>
                          {t.coverage_pct.toFixed(1)}%
                        </span>
                      </td>
                      <td className="py-2 pr-2 text-right tabular-nums text-neutral-500">
                        {t.last_start?.toLocaleString("pt-PT") ?? "—"}
                      </td>
                      <td className="py-2 pr-2">
                        {t.mode === "delta" ? (
                          <span
                            className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-700 dark:bg-blue-950 dark:text-blue-300"
                            title={`cursor_start=${t.cursor_start?.toLocaleString("pt-PT") ?? "?"} (last_start=${t.last_start?.toLocaleString("pt-PT") ?? "?"})`}
                          >
                            🔵 delta
                          </span>
                        ) : (
                          <span
                            className="inline-flex items-center gap-1 rounded-full bg-green-50 px-2 py-0.5 text-xs font-semibold text-green-700 dark:bg-green-950 dark:text-green-300"
                            title={`cursor_start=${t.cursor_start?.toLocaleString("pt-PT") ?? "?"}`}
                          >
                            🟢 backfill
                          </span>
                        )}
                      </td>
                      <td className="py-2 pr-2 text-right tabular-nums">
                        {t.last_run_stats ? (
                          <span className={t.last_run_stats.inserts_new > 0 ? "font-semibold text-green-600 dark:text-green-400" : "text-neutral-400"}>
                            {t.last_run_stats.inserts_new.toLocaleString("pt-PT")}
                          </span>
                        ) : (
                          <span className="text-neutral-400">—</span>
                        )}
                      </td>
                      <td className="py-2 pr-2 text-right tabular-nums">
                        {t.last_run_stats ? (
                          <span className={t.last_run_stats.updates_noop > 100 ? "text-amber-600 dark:text-amber-400" : "text-neutral-500"}>
                            {t.last_run_stats.updates_noop.toLocaleString("pt-PT")}
                          </span>
                        ) : (
                          <span className="text-neutral-400">—</span>
                        )}
                      </td>
                      <td className="py-2 pr-2 text-xs text-neutral-500">
                        {fmtDate(t.last_run_started_at)}
                      </td>
                      <td className="py-2 pr-2 text-xs">
                        {t.last_completed_full_pass_at ? (
                          <span className="text-green-600 dark:text-green-400">✓ {fmtDate(t.last_completed_full_pass_at)}</span>
                        ) : (
                          <span className="text-neutral-400">—</span>
                        )}
                      </td>
                      <td className="py-2 pr-2 text-right tabular-nums text-neutral-500">
                        {fmtAge(t.cursor_age_min)}
                      </td>
                      <td className="py-2 pr-2">
                        {t.running_now ? (
                          <span className="rounded-full bg-blue-100 px-2 py-0.5 text-xs font-semibold text-blue-700 dark:bg-blue-950 dark:text-blue-300">
                            running
                          </span>
                        ) : (
                          <span className="text-xs text-neutral-400">idle</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {data.recent_errors_24h.length > 0 && (
            <section className="mt-8">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400">
                Errors recentes ({data.recent_errors_24h.length})
              </h2>
              <pre className="mt-2 max-h-80 overflow-auto rounded-md border border-neutral-200 bg-neutral-50 p-3 text-xs leading-relaxed dark:border-neutral-800 dark:bg-neutral-900">
                {data.recent_errors_24h.join("\n")}
              </pre>
            </section>
          )}

          <p className="mt-8 text-xs text-neutral-400">
            Log overnight de hoje: {fmtDate(data.last_overnight_log_mtime)} · {data.last_overnight_log_size_bytes != null ? `${(data.last_overnight_log_size_bytes / 1024).toFixed(0)} KB` : "—"}
          </p>
        </>
      )}
    </div>
  );
}
