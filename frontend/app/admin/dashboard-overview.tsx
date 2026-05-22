"use client";

import { useEffect, useState } from "react";

const API_URL = "/api";

interface Health {
  db_connections_active: number;
  db_connections_max: number;
  last_overnight_at: string | null;
  last_digest_at: string | null;
  watchdog_kills_24h: number;
}

interface KPIs {
  total_users: number;
  active_7d: number;
  active_7d_pct: number;
  pro_features_total: number;
}

interface Funnel {
  signups_7d: number;
  signups_30d: number;
  verified_pct: number;
  first_action_pct: number;
}

interface UserRow {
  id: number;
  email: string;
  nome: string;
  plano: string;
  email_verified: boolean;
  last_login_at: string | null;
  n_alertas: number;
  n_notas: number;
  n_colecoes: number;
  n_searches_7d: number;
}

interface Activity {
  at: string;
  kind: string;
  detail: string;
}

interface Dashboard {
  health: Health;
  kpis: KPIs;
  funnel: Funnel;
  users: UserRow[];
  recent_activity: Activity[];
}

function ago(iso: string | null): string | null {
  if (!iso) return null;
  const ms = Date.now() - new Date(iso).getTime();
  const m = Math.floor(ms / 60000);
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h`;
  const d = Math.floor(h / 24);
  return `${d}d`;
}

function agoLabel(iso: string | null): string {
  const v = ago(iso);
  return v ? `há ${v}` : "—";
}

function healthColor(h: Health): "green" | "yellow" | "red" {
  if (h.db_connections_max - h.db_connections_active < 10) return "red";
  if (h.watchdog_kills_24h > 5) return "red";
  // Last overnight should be < 6h ago (cron every 5h)
  if (h.last_overnight_at) {
    const hours = (Date.now() - new Date(h.last_overnight_at).getTime()) / 3.6e6;
    if (hours > 8) return "yellow";
  }
  if (h.watchdog_kills_24h > 0) return "yellow";
  return "green";
}

const KIND_LABEL: Record<string, string> = {
  signup: "Novo registo",
  verify: "Email verificado",
  alerta: "Alerta criado",
  nota: "Nota criada",
  coleccao: "Coleção criada",
};

export function AdminDashboardOverview() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API_URL}/admin/dashboard`, { credentials: "include" })
      .then(async (r) => (r.ok ? setData(await r.json()) : setError("Erro a carregar")))
      .catch(() => setError("Erro de ligação"));
  }, []);

  if (error) {
    return <p className="text-sm text-red-600">{error}</p>;
  }

  if (!data) {
    return <p className="text-sm text-neutral-500">A carregar dashboard…</p>;
  }

  const h = data.health;
  const overall = healthColor(h);
  const bg =
    overall === "green"
      ? "bg-emerald-50 border-emerald-200 dark:bg-emerald-950 dark:border-emerald-900"
      : overall === "yellow"
      ? "bg-amber-50 border-amber-200 dark:bg-amber-950 dark:border-amber-900"
      : "bg-red-50 border-red-200 dark:bg-red-950 dark:border-red-900";

  return (
    <div className="space-y-6">
      {/* Health bar */}
      <div className={`rounded-lg border p-3 text-sm ${bg}`}>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          <Indicator label="DB conn" value={`${h.db_connections_active}/${h.db_connections_max}`} />
          <Indicator label="Overnight" value={agoLabel(h.last_overnight_at)} />
          <Indicator label="Digest" value={agoLabel(h.last_digest_at)} />
          <Indicator label="Watchdog 24h" value={String(h.watchdog_kills_24h)} />
          <Indicator label="Estado" value={overall.toUpperCase()} />
        </div>
      </div>

      {/* 3 KPIs */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Card title="Utilizadores" value={data.kpis.total_users} sub="total" />
        <Card
          title="Activos (7d)"
          value={data.kpis.active_7d}
          sub={`${data.kpis.active_7d_pct}% do total`}
        />
        <Card title="Pro features" value={data.kpis.pro_features_total} sub="alertas + notas + coleções" />
      </div>

      {/* Funnel */}
      <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
        <h3 className="text-sm font-semibold">Funnel signup</h3>
        <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Mini label="Signups 7d" value={data.funnel.signups_7d} />
          <Mini label="Signups 30d" value={data.funnel.signups_30d} />
          <Mini label="% verified" value={`${data.funnel.verified_pct}%`} />
          <Mini label="% 1ª acção" value={`${data.funnel.first_action_pct}%`} />
        </div>
        <p className="mt-3 text-xs text-neutral-500">
          1ª acção = ≥1 alerta, nota, coleção ou pesquisa registada.
        </p>
      </div>

      {/* Users enriched */}
      <div className="rounded-lg border border-neutral-200 dark:border-neutral-800">
        <h3 className="border-b border-neutral-200 px-4 py-2 text-sm font-semibold dark:border-neutral-800">
          Utilizadores (Top 50 recentes)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-sm">
            <thead>
              <tr className="border-b border-neutral-100 text-left text-xs text-neutral-500 dark:border-neutral-900">
                <th className="px-3 py-2">Email</th>
                <th className="px-3 py-2">Plano</th>
                <th className="px-3 py-2">Verif.</th>
                <th className="px-3 py-2">Last login</th>
                <th className="px-3 py-2 text-right">Alertas</th>
                <th className="px-3 py-2 text-right">Notas</th>
                <th className="px-3 py-2 text-right">Col.</th>
                <th className="px-3 py-2 text-right">Search 7d</th>
              </tr>
            </thead>
            <tbody>
              {data.users.map((u) => (
                <tr key={u.id} className="border-b border-neutral-100 last:border-0 dark:border-neutral-900">
                  <td className="px-3 py-2">
                    <div className="flex flex-col">
                      <span className="font-medium truncate max-w-[200px]" title={u.nome || ""}>{u.nome || "—"}</span>
                      <span className="text-xs text-neutral-500 truncate max-w-[200px]" title={u.email}>{u.email}</span>
                    </div>
                  </td>
                  <td className="px-3 py-2">
                    <span className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                      u.plano === "pro"
                        ? "bg-amber-100 text-amber-700 dark:bg-amber-900 dark:text-amber-300"
                        : "bg-neutral-100 text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300"
                    }`}>{u.plano}</span>
                  </td>
                  <td className="px-3 py-2">{u.email_verified ? "✅" : "—"}</td>
                  <td className="px-3 py-2 text-neutral-500 whitespace-nowrap">{agoLabel(u.last_login_at)}</td>
                  <td className="px-3 py-2 text-right">{u.n_alertas}</td>
                  <td className="px-3 py-2 text-right">{u.n_notas}</td>
                  <td className="px-3 py-2 text-right">{u.n_colecoes}</td>
                  <td className="px-3 py-2 text-right">{u.n_searches_7d}</td>
                </tr>
              ))}
              {data.users.length === 0 && (
                <tr><td colSpan={8} className="px-3 py-6 text-center text-neutral-500">Sem utilizadores.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent activity */}
      <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
        <h3 className="text-sm font-semibold">Actividade recente</h3>
        <ul className="mt-3 space-y-1.5 text-sm">
          {data.recent_activity.length === 0 && (
            <li className="text-neutral-500">Nada recente.</li>
          )}
          {data.recent_activity.map((a, i) => (
            <li key={i} className="flex items-baseline justify-between gap-3 border-b border-neutral-100 pb-1.5 last:border-0 dark:border-neutral-900">
              <span>
                <span className="rounded bg-neutral-100 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
                  {KIND_LABEL[a.kind] || a.kind}
                </span>{" "}
                <span className="text-neutral-700 dark:text-neutral-300">{a.detail}</span>
              </span>
              <span className="text-xs text-neutral-500 whitespace-nowrap">{agoLabel(a.at)}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Indicator({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col">
      <span className="text-[10px] uppercase tracking-wider text-neutral-500">{label}</span>
      <span className="font-medium">{value}</span>
    </div>
  );
}

function Card({ title, value, sub }: { title: string; value: number | string; sub?: string }) {
  return (
    <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
      <p className="text-xs uppercase tracking-wider text-neutral-500">{title}</p>
      <p className="mt-1 text-3xl font-bold">{value}</p>
      {sub && <p className="mt-1 text-xs text-neutral-500">{sub}</p>}
    </div>
  );
}

function Mini({ label, value }: { label: string; value: number | string }) {
  return (
    <div>
      <p className="text-[10px] uppercase tracking-wider text-neutral-500">{label}</p>
      <p className="mt-0.5 text-xl font-semibold">{value}</p>
    </div>
  );
}
