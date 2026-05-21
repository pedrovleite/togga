"use client";

import { useEffect, useState } from "react";
import { ConfirmModal } from "../components/confirm-modal";

const API_URL = "/api";

const TRIBUNAIS = [
  "STJ", "STA", "TC", "TCON",
  "TRL", "TRP", "TRC", "TRG", "TRE",
  "TCAS", "TCAN",
];

interface Alerta {
  id: number;
  nome: string | null;
  query: string;
  tribunais: string[] | null;
  area_tematica: string | null;
  ativo: boolean;
  criado_em: string;
}

const HORAS = Array.from({ length: 24 }, (_, i) => i);

export default function AlertasPage() {
  const [alertas, setAlertas] = useState<Alerta[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [nome, setNome] = useState("");
  const [query, setQuery] = useState("");
  const [areaTematica, setAreaTematica] = useState("");
  const [selectedTribunais, setSelectedTribunais] = useState<string[]>([]);
  const [creating, setCreating] = useState(false);
  const [deleteId, setDeleteId] = useState<number | null>(null);
  const [digestHora, setDigestHora] = useState<number>(8);

  async function fetchAlertas() {
    try {
      const res = await fetch(`${API_URL}/pro/alertas`, { credentials: "include" });
      if (res.status === 401) {
        setError("login");
        return;
      }
      if (res.status === 403) {
        setError("pro");
        return;
      }
      if (res.ok) {
        setAlertas(await res.json());
      }
    } catch {
      setError("Erro ao carregar alertas");
    } finally {
      setLoading(false);
    }
  }

  async function fetchDigestHora() {
    try {
      const res = await fetch(`${API_URL}/auth/me`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        if (typeof data.digest_hora === "number") {
          setDigestHora(data.digest_hora);
        }
      }
    } catch { /* ignore */ }
  }

  async function updateDigestHora(h: number) {
    setDigestHora(h);
    await fetch(`${API_URL}/auth/me/digest-hora`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ digest_hora: h }),
    });
  }

  useEffect(() => {
    fetchAlertas();
    fetchDigestHora();
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (!q) return;

    setCreating(true);
    try {
      const res = await fetch(`${API_URL}/pro/alertas`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          nome: nome.trim() || null,
          query: q,
          tribunais: selectedTribunais.length > 0 ? selectedTribunais : null,
          area_tematica: areaTematica.trim() || null,
        }),
      });
      if (res.ok) {
        setNome("");
        setQuery("");
        setAreaTematica("");
        setSelectedTribunais([]);
        fetchAlertas();
      } else {
        const data = await res.json();
        setError(data.detail || "Erro ao criar alerta");
        setTimeout(() => setError(""), 3000);
      }
    } catch {
      setError("Erro de ligacao");
    } finally {
      setCreating(false);
    }
  }

  async function handleToggle(id: number) {
    await fetch(`${API_URL}/pro/alertas/${id}`, {
      method: "PATCH",
      credentials: "include",
    });
    fetchAlertas();
  }

  async function handleDelete() {
    if (deleteId === null) return;
    await fetch(`${API_URL}/pro/alertas/${deleteId}`, {
      method: "DELETE",
      credentials: "include",
    });
    setDeleteId(null);
    fetchAlertas();
  }

  function toggleTribunal(code: string) {
    setSelectedTribunais((prev) =>
      prev.includes(code) ? prev.filter((t) => t !== code) : [...prev, code]
    );
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <p className="text-neutral-500">A carregar...</p>
      </div>
    );
  }

  if (error === "login") {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8 text-center">
        <h1 className="text-2xl font-bold">Alertas</h1>
        <p className="mt-4 text-neutral-500">
          Faca <a href="/auth/login" className="underline">login</a> para gerir os seus alertas.
        </p>
      </div>
    );
  }

  if (error === "pro") {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8 text-center">
        <h1 className="text-2xl font-bold">Alertas</h1>
        <p className="mt-4 text-neutral-500">
          Os alertas sao uma funcionalidade do plano{" "}
          <a href="/pro" className="font-medium underline">Pro</a>.
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <h1 className="text-2xl font-bold">Alertas</h1>
      <p className="mt-1 text-sm text-neutral-500">
        Receba um email quando surgirem novos acordaos para os seus temas.
      </p>

      {error && error !== "login" && error !== "pro" && (
        <p className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">
          {error}
        </p>
      )}

      {/* Digest hour picker */}
      <div className="mt-6 flex items-center justify-between rounded-lg border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-900">
        <div>
          <p className="text-sm font-medium">Receber digest diário às</p>
          <p className="text-xs text-neutral-500">
            1 email/dia com novidades de todos os alertas activos
          </p>
        </div>
        <select
          value={digestHora}
          onChange={(e) => updateDigestHora(parseInt(e.target.value, 10))}
          className="rounded-lg border border-neutral-300 bg-white px-3 py-1.5 text-sm dark:border-neutral-700 dark:bg-neutral-800"
        >
          {HORAS.map((h) => (
            <option key={h} value={h}>
              {h.toString().padStart(2, "0")}:00 (Lisboa)
            </option>
          ))}
        </select>
      </div>

      {/* Create form */}
      <form onSubmit={handleCreate} className="mt-4 rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
        <label className="text-sm font-medium">Novo alerta</label>
        <input
          type="text"
          value={nome}
          onChange={(e) => setNome(e.target.value)}
          placeholder="Nome (opcional, ex: Casos médicos)"
          className="mt-2 w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500 dark:border-neutral-700 dark:bg-neutral-900"
        />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ex: responsabilidade civil extracontratual"
          className="mt-2 w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500 dark:border-neutral-700 dark:bg-neutral-900"
        />
        <input
          type="text"
          value={areaTematica}
          onChange={(e) => setAreaTematica(e.target.value)}
          placeholder="Área temática (opcional, ex: Direito Penal)"
          className="mt-2 w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500 dark:border-neutral-700 dark:bg-neutral-900"
        />

        <div className="mt-3">
          <label className="text-xs text-neutral-500">Tribunais (opcional — vazio = todos)</label>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {TRIBUNAIS.map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => toggleTribunal(code)}
                className={`rounded-full border px-2.5 py-0.5 text-xs transition ${
                  selectedTribunais.includes(code)
                    ? "border-neutral-900 bg-neutral-900 text-white dark:border-white dark:bg-white dark:text-neutral-900"
                    : "border-neutral-200 text-neutral-500 hover:border-neutral-400 dark:border-neutral-700"
                }`}
              >
                {code}
              </button>
            ))}
          </div>
        </div>

        <button
          type="submit"
          disabled={creating || !query.trim()}
          className="mt-4 rounded-lg bg-neutral-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-neutral-700 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
        >
          {creating ? "A criar..." : "Criar alerta"}
        </button>
      </form>

      {/* List */}
      <div className="mt-6 space-y-3">
        {alertas.length === 0 && (
          <p className="text-sm text-neutral-400">Ainda nao tem alertas.</p>
        )}

        {alertas.map((a) => (
          <div
            key={a.id}
            className={`flex items-center justify-between rounded-lg border p-4 transition ${
              a.ativo
                ? "border-neutral-200 dark:border-neutral-800"
                : "border-neutral-100 opacity-50 dark:border-neutral-900"
            }`}
          >
            <div>
              {a.nome && (
                <p className="text-xs font-medium uppercase tracking-wide text-neutral-400">{a.nome}</p>
              )}
              <p className="text-sm font-medium">{a.query}</p>
              <div className="mt-1 flex items-center gap-2">
                {a.tribunais ? (
                  a.tribunais.map((t) => (
                    <span
                      key={t}
                      className="rounded bg-neutral-100 px-1.5 py-0.5 text-[10px] font-semibold text-neutral-500 dark:bg-neutral-800"
                    >
                      {t}
                    </span>
                  ))
                ) : (
                  <span className="text-[10px] text-neutral-400">Todos os tribunais</span>
                )}
                {a.area_tematica && (
                  <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[10px] text-blue-700 dark:bg-blue-950 dark:text-blue-300">
                    {a.area_tematica}
                  </span>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => handleToggle(a.id)}
                className={`rounded-full px-3 py-1 text-xs transition ${
                  a.ativo
                    ? "bg-green-100 text-green-700 hover:bg-green-200 dark:bg-green-900 dark:text-green-300"
                    : "bg-neutral-100 text-neutral-500 hover:bg-neutral-200 dark:bg-neutral-800"
                }`}
              >
                {a.ativo ? "Ativo" : "Pausado"}
              </button>
              <button
                onClick={() => setDeleteId(a.id)}
                className="rounded-full px-2 py-1 text-xs text-red-500 transition hover:bg-red-50 dark:hover:bg-red-950"
              >
                Apagar
              </button>
            </div>
          </div>
        ))}
      </div>

      <ConfirmModal
        open={deleteId !== null}
        title="Apagar alerta"
        message="Tem a certeza que quer apagar este alerta?"
        confirmLabel="Apagar"
        danger
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
}
