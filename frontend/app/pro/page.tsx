"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ConfirmModal } from "../components/confirm-modal";
import { usePublicConfig } from "../lib/use-config";

const API_URL = "/api";

interface User {
  id: number;
  email: string;
  nome: string;
  plano: string;
  plano_ativo_ate: string | null;
}

export default function ProPage() {
  const config = usePublicConfig();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(false);
  const [cancelLoading, setCancelLoading] = useState(false);
  const [showCancel, setShowCancel] = useState(false);
  const [message, setMessage] = useState("");

  if (config?.beta_mode) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h1 className="text-2xl font-bold">Em beta privado</h1>
        <p className="mt-3 text-sm text-neutral-500">
          O Togga está a ser testado por um grupo restrito. As subscrições
          serão abertas brevemente.
        </p>
        <Link href="/" className="mt-6 inline-block text-sm underline">
          ← Voltar
        </Link>
      </div>
    );
  }

  useEffect(() => {
    fetch(`${API_URL}/auth/me`, { credentials: "include" })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setUser(data))
      .catch(() => null);
  }, []);

  async function handleCheckout(plano: "mensal" | "anual") {
    if (!user) {
      window.location.href = "/auth/register";
      return;
    }
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/payments/checkout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ plano }),
      });
      if (res.ok) {
        const data = await res.json();
        window.location.href = data.checkout_url;
      } else {
        setMessage("Erro ao criar sessão de pagamento");
      }
    } catch {
      setMessage("Erro de ligação ao servidor");
    } finally {
      setLoading(false);
    }
  }

  async function handleCancel() {
    setShowCancel(false);
    setCancelLoading(true);
    try {
      const res = await fetch(`${API_URL}/payments/cancel`, {
        method: "POST",
        credentials: "include",
      });
      const data = await res.json();
      setMessage(data.message || data.detail || "Subscrição cancelada");
    } catch {
      setMessage("Erro ao cancelar");
    } finally {
      setCancelLoading(false);
    }
  }

  const isPro = user?.plano === "pro";

  return (
    <div className="flex flex-1 items-center justify-center px-4 py-16">
      <div className="w-full max-w-lg text-center">
        <h1 className="text-3xl font-bold">Togga Pro</h1>
        <p className="mt-2 text-neutral-600 dark:text-neutral-400">
          Pesquisa avançada de jurisprudência sem limites
        </p>

        {message && (
          <p className="mt-4 rounded-lg bg-blue-50 px-3 py-2 text-sm text-blue-700 dark:bg-blue-950 dark:text-blue-300">
            {message}
          </p>
        )}

        {isPro ? (
          /* User is Pro — show status */
          <div className="mt-8 rounded-xl border border-amber-200 bg-amber-50 p-6 text-left dark:border-amber-800 dark:bg-amber-950">
            <div className="flex items-center gap-2">
              <span className="rounded bg-amber-200 px-2 py-0.5 text-xs font-bold text-amber-800 dark:bg-amber-800 dark:text-amber-200">
                PRO
              </span>
              <h2 className="text-lg font-semibold">Subscrição ativa</h2>
            </div>
            {user?.plano_ativo_ate && (
              <p className="mt-2 text-sm text-neutral-600 dark:text-neutral-400">
                Ativa até {new Date(user.plano_ativo_ate).toLocaleDateString("pt-PT", { year: "numeric", month: "long", day: "numeric" })}
              </p>
            )}
            <ConfirmModal
              open={showCancel}
              title="Cancelar subscrição"
              message="O acesso Pro mantém-se até ao fim do período pago. Tem a certeza?"
              confirmLabel="Cancelar subscrição"
              danger
              onConfirm={handleCancel}
              onCancel={() => setShowCancel(false)}
            />
            <button
              onClick={() => setShowCancel(true)}
              disabled={cancelLoading}
              className="mt-4 rounded-lg border border-neutral-300 px-4 py-2 text-sm text-neutral-600 transition hover:bg-neutral-100 disabled:opacity-50 dark:border-neutral-600 dark:text-neutral-400 dark:hover:bg-neutral-800"
            >
              {cancelLoading ? "A cancelar..." : "Cancelar subscrição"}
            </button>
          </div>
        ) : (
          /* User is Free or anonymous — show plans */
          <>
            {/* Comparison */}
            <div className="mt-8 overflow-hidden rounded-xl border border-neutral-200 text-left text-sm dark:border-neutral-800">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-neutral-200 dark:border-neutral-800">
                    <th className="px-4 py-3 text-left font-medium text-neutral-500">Funcionalidade</th>
                    <th className="px-4 py-3 text-center font-medium text-neutral-500">Grátis</th>
                    <th className="px-4 py-3 text-center font-medium text-amber-700 dark:text-amber-400">Pro</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-neutral-100 dark:divide-neutral-800">
                  {[
                    ["Pesquisas por dia", "3", "Ilimitadas"],
                    ["Texto integral", "Sim", "Sim"],
                    ["Download PDF", "Sim", "Sim"],
                    ["Alertas de jurisprudência", "—", "Sim"],
                    ["Exportação de resultados", "—", "Sim"],
                    ["Suporte prioritário", "—", "Sim"],
                  ].map(([feat, free, pro]) => (
                    <tr key={feat}>
                      <td className="px-4 py-2.5 text-neutral-700 dark:text-neutral-300">{feat}</td>
                      <td className="px-4 py-2.5 text-center text-neutral-500">{free}</td>
                      <td className="px-4 py-2.5 text-center font-medium text-neutral-800 dark:text-neutral-200">{pro}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pricing */}
            <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-neutral-200 p-5 dark:border-neutral-800">
                <p className="text-sm text-neutral-500">Mensal</p>
                <p className="mt-1 text-3xl font-bold">
                  3.90€<span className="text-base font-normal text-neutral-400">/mês</span>
                </p>
                <button
                  onClick={() => handleCheckout("mensal")}
                  disabled={loading}
                  className="mt-4 w-full rounded-lg bg-neutral-900 py-2.5 text-sm font-medium text-white transition hover:bg-neutral-700 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
                >
                  {loading ? "A redirecionar..." : "Subscrever mensal"}
                </button>
              </div>
              <div className="rounded-xl border-2 border-amber-400 p-5 dark:border-amber-600">
                <div className="flex items-center gap-2">
                  <p className="text-sm text-neutral-500">Anual</p>
                  <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-700 dark:bg-amber-900 dark:text-amber-300">
                    2 meses grátis
                  </span>
                </div>
                <p className="mt-1 text-3xl font-bold">
                  39€<span className="text-base font-normal text-neutral-400">/ano</span>
                </p>
                <button
                  onClick={() => handleCheckout("anual")}
                  disabled={loading}
                  className="mt-4 w-full rounded-lg bg-amber-600 py-2.5 text-sm font-medium text-white transition hover:bg-amber-500 disabled:opacity-50"
                >
                  {loading ? "A redirecionar..." : "Subscrever anual"}
                </button>
              </div>
            </div>

            {!user && (
              <p className="mt-6 text-xs text-neutral-400">
                <Link href="/auth/register" className="underline">Crie uma conta grátis</Link> para começar com 3 pesquisas por dia.
              </p>
            )}
          </>
        )}
      </div>
    </div>
  );
}
