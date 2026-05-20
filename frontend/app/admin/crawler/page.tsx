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
  pct_util_7d: number | null;
  sparkline_14d: (number | null)[];
  rescan_watchdog_flag: boolean;
  rescan_watchdog_since: string | null;
  rescan_watchdog_consecutive: number;
  rows_per_unique_proc: number | null;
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
  rate_24h: number;
  rate_7d_median: number;
}

interface Freshness {
  p50_hours: number | null;
  p95_hours: number | null;
  p99_hours: number | null;
  sample_size: number;
  window_days: number;
}

interface MonthlyRescanStatus {
  last_run_at: string | null;
  duration_sec: number | null;
  inserts_recovered: number | null;
  changed_flagged: number | null;
}

interface EtaMilestone {
  pct: number;
  eta_date: string | null;
  days_remaining: number | null;
  rate_used: "3d" | "7d" | "14d" | "insufficient_data";
  target_count: number;
  reached: boolean;
}

interface CoverageEta {
  current_count: number;
  total_universe: number;
  current_coverage_pct: number;
  rate_3d: number | null;
  rate_7d: number | null;
  rate_14d: number | null;
  milestones: EtaMilestone[];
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

// Story 5.3: tooltip com 3 dias chave para evitar interpretação enganosa
// da média ponderada 7d. Sparkline tem 14 valores oldest-first; índices
// 13 (hoje), 12 (ontem), 7 (há 7 dias atrás).
function fmtPctOrDash(v: number | null | undefined): string {
  return v == null ? "—" : `${(v * 100).toFixed(0)}%`;
}

function buildUtilTooltip(t: TribunalStatus): string {
  const sk = t.sparkline_14d;
  if (sk.length < 14) return "fracção útil dos últimos 7 dias";
  const hoje = sk[13];
  const ontem = sk[12];
  const ha7d = sk[7];
  const candidato =
    t.pct_util_7d !== null && t.pct_util_7d < 0.3
      ? " — candidato a delta-only"
      : "";
  return [
    `Hoje: ${fmtPctOrDash(hoje)}`,
    `Ontem: ${fmtPctOrDash(ontem)}`,
    `Há 7 dias: ${fmtPctOrDash(ha7d)}`,
    `Média 7d ponderada por scraped${candidato}`,
  ].join("\n");
}

// Story 3.1: sparkline inline SVG. 14 valores 0..1 ou null.
// Width fixa (60px), height 16px. Cor amber se algum dia <30%.
function Sparkline({ values }: { values: (number | null)[] }) {
  if (values.length === 0) return <span className="text-neutral-400">—</span>;
  const W = 60;
  const H = 16;
  const n = values.length;
  const step = n > 1 ? W / (n - 1) : 0;
  const pts: string[] = [];
  values.forEach((v, i) => {
    if (v == null) return;
    const x = i * step;
    // Invertido (y=0 é topo no SVG): 1.0 → topo, 0 → fundo
    const y = H - v * H;
    pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
  });
  const hasLow = values.some((v) => v != null && v < 0.3);
  const stroke = hasLow ? "rgb(217 119 6)" : "rgb(34 197 94)"; // amber-600 / green-500
  return (
    <svg
      width={W}
      height={H}
      viewBox={`0 0 ${W} ${H}`}
      className="inline-block align-middle"
      aria-hidden="true"
    >
      {pts.length > 1 && (
        <polyline points={pts.join(" ")} fill="none" stroke={stroke} strokeWidth="1.5" />
      )}
      {pts.length === 1 && (
        <circle cx={pts[0].split(",")[0]} cy={pts[0].split(",")[1]} r="1.5" fill={stroke} />
      )}
    </svg>
  );
}

export default function CrawlerStatusPage() {
  const router = useRouter();
  const [authChecked, setAuthChecked] = useState(false);
  const [allowed, setAllowed] = useState(false);
  const [data, setData] = useState<CrawlerStatus | null>(null);
  const [eta, setEta] = useState<CoverageEta | null>(null);
  const [rescan, setRescan] = useState<MonthlyRescanStatus | null>(null);
  const [freshness, setFreshness] = useState<Freshness | null>(null);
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
    fetch(`${API_URL}/admin/crawler/eta`, { credentials: "include" })
      .then(async (r) => (r.ok ? r.json() : null))
      .then((d) => d && setEta(d))
      .catch(() => {});
    fetch(`${API_URL}/admin/crawler/monthly-rescan-status`, { credentials: "include" })
      .then(async (r) => (r.ok ? r.json() : null))
      .then((d) => d && setRescan(d))
      .catch(() => {});
    fetch(`${API_URL}/admin/crawler/freshness`, { credentials: "include" })
      .then(async (r) => (r.ok ? r.json() : null))
      .then((d) => d && setFreshness(d))
      .catch(() => {});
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

  const dismissWatchdog = useCallback(
    async (tribunal: string) => {
      await fetch(`${API_URL}/admin/crawler/${tribunal}/dismiss-watchdog`, {
        method: "POST",
        credentials: "include",
      });
      load();
    },
    [load],
  );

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

          {/* Story 3.2: ETA milestones 50/80/100% */}
          {eta && eta.milestones.length === 3 && (
            <section className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
              {eta.milestones.map((m) => {
                const insufficient = m.rate_used === "insufficient_data";
                const isWarn =
                  !m.reached &&
                  !insufficient &&
                  (eta.rate_3d ?? 0) > 0 &&
                  (eta.rate_3d ?? 0) < 5000;
                const bg = m.reached
                  ? "border-green-300 bg-green-50/60 dark:border-green-900 dark:bg-green-950/30"
                  : isWarn
                  ? "border-red-300 bg-red-50/60 dark:border-red-900 dark:bg-red-950/30"
                  : "border-neutral-200 bg-neutral-50/50 dark:border-neutral-800 dark:bg-neutral-900/50";
                const tooltip = insufficient
                  ? "rate insuficiente — sem dados nos últimos 14 dias"
                  : `ritmo usado: ${m.rate_used} | rate_3d=${
                      eta.rate_3d?.toFixed(0) ?? "—"
                    }/d | target: ${m.target_count.toLocaleString("pt-PT")}`;
                return (
                  <div
                    key={m.pct}
                    className={`rounded-xl border p-4 ${bg}`}
                    title={tooltip}
                  >
                    <p className="text-xs uppercase tracking-wider text-neutral-400">
                      {m.pct}% de cobertura
                    </p>
                    {m.reached ? (
                      <p className="mt-1 text-2xl font-bold text-green-600 dark:text-green-400">
                        ✓ atingido
                      </p>
                    ) : insufficient ? (
                      <p className="mt-1 text-2xl font-bold text-neutral-400">
                        —
                      </p>
                    ) : (
                      <>
                        <p className="mt-1 text-2xl font-bold tabular-nums">
                          em {m.days_remaining}{" "}
                          <span className="text-base font-normal text-neutral-500">
                            dias
                          </span>
                        </p>
                        <p className="mt-0.5 text-xs text-neutral-500">
                          {m.eta_date} · ritmo {m.rate_used}
                          {isWarn && (
                            <span className="ml-1 font-semibold text-red-600 dark:text-red-400">
                              · ritmo muito baixo
                            </span>
                          )}
                        </p>
                      </>
                    )}
                  </div>
                );
              })}
            </section>
          )}

          {/* Story 3.3: widget ritmo 24h vs mediana 7d */}
          {(() => {
            const r24 = data.rate_24h;
            const med = data.rate_7d_median;
            const pct = med > 0 ? r24 / med : null;
            const color =
              pct == null
                ? "text-neutral-400"
                : pct < 0.5
                ? "text-red-600 dark:text-red-400"
                : pct < 0.8
                ? "text-amber-600 dark:text-amber-400"
                : "text-green-600 dark:text-green-400";
            const bg =
              pct != null && pct < 0.5
                ? "border-red-300 bg-red-50/60 dark:border-red-900 dark:bg-red-950/30"
                : "border-neutral-200 bg-neutral-50/50 dark:border-neutral-800 dark:bg-neutral-900/50";
            return (
              <section className={`mt-4 rounded-xl border p-4 ${bg}`}>
                <div className="flex items-baseline justify-between gap-4">
                  <div>
                    <p className="text-xs uppercase tracking-wider text-neutral-400">
                      Ritmo 24h vs mediana 7d
                    </p>
                    <p className={`mt-1 text-2xl font-bold tabular-nums ${color}`}>
                      {r24.toLocaleString("pt-PT")}{" "}
                      <span className="text-base font-normal text-neutral-400">
                        / {med.toLocaleString("pt-PT")}
                      </span>{" "}
                      {pct != null && (
                        <span className="text-base font-semibold">
                          ({(pct * 100).toFixed(0)}%)
                        </span>
                      )}
                    </p>
                  </div>
                  {pct != null && pct < 0.5 && med >= 1000 && (
                    <span className="rounded-full bg-red-100 px-3 py-1 text-xs font-semibold text-red-700 dark:bg-red-900/60 dark:text-red-300">
                      ⚠️ drop &lt;50%
                    </span>
                  )}
                </div>
              </section>
            );
          })()}

          {/* Story 3.4: latência publicação→DB p95 */}
          {freshness && freshness.sample_size > 0 && (() => {
            const p95 = freshness.p95_hours ?? 0;
            const target = 24;
            const color =
              p95 < target
                ? "text-green-600 dark:text-green-400"
                : p95 < target * 2
                ? "text-amber-600 dark:text-amber-400"
                : "text-red-600 dark:text-red-400";
            return (
              <section
                className="mt-4 rounded-xl border border-neutral-200 bg-neutral-50/50 p-4 dark:border-neutral-800 dark:bg-neutral-900/50"
                title={`p50=${freshness.p50_hours}h · p99=${freshness.p99_hours}h · n=${freshness.sample_size} acórdãos (últimos 7d, apenas delta mode)`}
              >
                <p className="text-xs uppercase tracking-wider text-neutral-400">
                  Latência publicação → DB (p95, últimos 7d)
                </p>
                <p className={`mt-1 text-2xl font-bold tabular-nums ${color}`}>
                  {p95.toFixed(1)}h{" "}
                  <span className="text-base font-normal text-neutral-500">
                    / target &lt; {target}h (NFR-1)
                  </span>
                </p>
                <p className="mt-1 text-xs text-neutral-500">
                  p50 {freshness.p50_hours?.toFixed(1)}h · p99 {freshness.p99_hours?.toFixed(1)}h · n={freshness.sample_size}
                </p>
              </section>
            );
          })()}

          {/* Story 4.5: última monthly full re-scan */}
          {rescan && (
            <p className="mt-4 text-xs text-neutral-500">
              {rescan.last_run_at ? (
                <>
                  Última rescan mensal: <span className="font-mono">{fmtDate(rescan.last_run_at)}</span>
                  {" "}— recuperou{" "}
                  <span className="font-semibold text-foreground">
                    {rescan.inserts_recovered?.toLocaleString("pt-PT") ?? 0}
                  </span>{" "}
                  acórdãos novos, flagou{" "}
                  <span className="font-semibold text-foreground">
                    {rescan.changed_flagged?.toLocaleString("pt-PT") ?? 0}
                  </span>{" "}
                  modificações retroactivas
                  {rescan.duration_sec && (
                    <span className="text-neutral-400">
                      {" "}· {Math.round(rescan.duration_sec / 60)} min
                    </span>
                  )}
                </>
              ) : (
                <>Última rescan mensal: <span className="text-neutral-400">ainda não correu</span> (cron 1º dia mês 02h UTC)</>
              )}
            </p>
          )}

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
                    <th className="py-2 pr-2 text-right" title="rows / unique processo. > 1.0 = multi-acórdão activo (PRD multi-acordao)">Ratio</th>
                    <th className="py-2 pr-2 text-right">Cursor</th>
                    <th className="py-2 pr-2">Modo</th>
                    <th
                      className="py-2 pr-2"
                      title="Útil = (inserts_new + updates_changed) / scraped — média ponderada dos últimos 7 dias. Sparkline mostra 14 dias."
                    >
                      Útil 7d
                    </th>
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
                      className={
                        "border-b border-neutral-100 dark:border-neutral-900 " +
                        (t.rescan_watchdog_flag
                          ? "bg-amber-50/40 dark:bg-amber-950/20"
                          : "")
                      }
                    >
                      <td className="py-2 pr-2 font-semibold">
                        <div className="flex items-center gap-2">
                          {t.tribunal}
                          {t.rescan_watchdog_flag && (
                            <span
                              className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-700 dark:bg-amber-900/60 dark:text-amber-300"
                              title={`re-scan inútil há ${t.rescan_watchdog_consecutive} runs (${t.rescan_watchdog_since ? fmtDate(t.rescan_watchdog_since) : "?"})`}
                            >
                              ⚠ watchdog
                            </span>
                          )}
                        </div>
                        {t.rescan_watchdog_flag && (
                          <button
                            className="mt-1 text-[10px] font-normal text-amber-700 underline hover:no-underline dark:text-amber-300"
                            onClick={() => dismissWatchdog(t.tribunal)}
                          >
                            dismiss
                          </button>
                        )}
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
                      <td className="py-2 pr-2 text-right tabular-nums">
                        {t.rows_per_unique_proc !== null && t.rows_per_unique_proc !== undefined ? (
                          <span className={t.rows_per_unique_proc > 1.0 ? "font-semibold text-green-600 dark:text-green-400" : "text-neutral-500"} title="rows / unique processo">
                            {t.rows_per_unique_proc.toFixed(3)}
                          </span>
                        ) : (
                          <span className="text-neutral-400">—</span>
                        )}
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
                      <td
                        className={
                          "py-2 pr-2 " +
                          (t.pct_util_7d !== null && t.pct_util_7d < 0.3
                            ? "bg-amber-50/60 dark:bg-amber-950/30"
                            : "")
                        }
                        title={buildUtilTooltip(t)}
                      >
                        <div className="flex items-center gap-2">
                          <span
                            className={
                              "tabular-nums text-xs " +
                              (t.pct_util_7d == null
                                ? "text-neutral-400"
                                : t.pct_util_7d < 0.3
                                ? "font-semibold text-amber-700 dark:text-amber-400"
                                : "text-neutral-700 dark:text-neutral-300")
                            }
                          >
                            {t.pct_util_7d == null
                              ? "—"
                              : `${(t.pct_util_7d * 100).toFixed(0)}%`}
                          </span>
                          <Sparkline values={t.sparkline_14d} />
                        </div>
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
