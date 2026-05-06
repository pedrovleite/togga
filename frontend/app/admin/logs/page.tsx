"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

const API_URL = "/api";

interface LogResponse {
  service: string;
  lines: number;
  size_bytes: number;
  mtime: string | null;
  content: string;
}

const LINE_OPTIONS = [100, 200, 500, 1000];
const SERVICE_LABELS: Record<string, string> = {
  "overnight": "Overnight crawl (22h)",
  "backup": "Backup Postgres (4h)",
  "daily-update": "Daily update (6:30h)",
  "certbot": "Certbot renew (mensal)",
};

export default function AdminLogsPage() {
  const router = useRouter();
  const [authChecked, setAuthChecked] = useState(false);
  const [allowed, setAllowed] = useState(false);

  const [services, setServices] = useState<string[]>([]);
  const [service, setService] = useState<string>("overnight");
  const [lines, setLines] = useState(200);
  const [data, setData] = useState<LogResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
    fetch(`${API_URL}/admin/logs/services`, { credentials: "include" })
      .then((r) => r.json())
      .then(setServices);
  }, [allowed]);

  const load = useCallback(() => {
    if (!allowed) return;
    setLoading(true);
    setError(null);
    fetch(
      `${API_URL}/admin/logs?service=${encodeURIComponent(service)}&lines=${lines}`,
      { credentials: "include" },
    )
      .then(async (r) => {
        if (!r.ok) throw new Error(`${r.status}: ${await r.text()}`);
        return r.json();
      })
      .then(setData)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [allowed, service, lines]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!autoRefresh) return;
    const t = setInterval(load, 10_000);
    return () => clearInterval(t);
  }, [autoRefresh, load]);

  if (!authChecked || !allowed) {
    return <div className="mx-auto max-w-5xl px-4 py-16 text-center text-neutral-500">A carregar...</div>;
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Logs</h1>
        <Link
          href="/admin"
          className="text-sm text-neutral-500 hover:text-foreground"
        >
          ← Voltar
        </Link>
      </div>

      <div className="mt-6 flex flex-wrap items-end gap-3">
        <div>
          <label className="block text-xs font-medium text-neutral-500">Serviço</label>
          <select
            value={service}
            onChange={(e) => setService(e.target.value)}
            className="mt-1 rounded-lg border border-neutral-300 bg-white px-3 py-1.5 text-sm dark:border-neutral-700 dark:bg-neutral-900"
          >
            {services.map((s) => (
              <option key={s} value={s}>
                {SERVICE_LABELS[s] || s}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-neutral-500">Linhas</label>
          <select
            value={lines}
            onChange={(e) => setLines(parseInt(e.target.value, 10))}
            className="mt-1 rounded-lg border border-neutral-300 bg-white px-3 py-1.5 text-sm dark:border-neutral-700 dark:bg-neutral-900"
          >
            {LINE_OPTIONS.map((n) => (
              <option key={n} value={n}>{n}</option>
            ))}
          </select>
        </div>

        <button
          onClick={load}
          disabled={loading}
          className="rounded-lg bg-neutral-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-neutral-700 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
        >
          {loading ? "A carregar..." : "Refresh"}
        </button>

        <label className="flex items-center gap-2 text-sm text-neutral-600 dark:text-neutral-400">
          <input
            type="checkbox"
            checked={autoRefresh}
            onChange={(e) => setAutoRefresh(e.target.checked)}
          />
          Auto-refresh 10s
        </label>
      </div>

      {data && (
        <div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 text-xs text-neutral-500">
          <span>Linhas: <span className="font-mono">{data.lines}</span></span>
          <span>Tamanho ficheiro: <span className="font-mono">{formatSize(data.size_bytes)}</span></span>
          {data.mtime && (
            <span>Última modificação: <span className="font-mono">{new Date(data.mtime).toLocaleString("pt-PT")}</span></span>
          )}
        </div>
      )}

      {error && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300">
          {error}
        </div>
      )}

      <pre className="mt-4 max-h-[70vh] overflow-auto rounded-lg border border-neutral-200 bg-neutral-50 p-3 font-mono text-xs leading-relaxed text-neutral-800 dark:border-neutral-800 dark:bg-neutral-950 dark:text-neutral-300">
        {data?.content || (loading ? "A carregar..." : "(sem conteúdo)")}
      </pre>
    </div>
  );
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
