"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type Status = "loading" | "success" | "invalid" | "error";

export default function UnsubscribePage() {
  const [status, setStatus] = useState<Status>("loading");
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token");
    if (!token) {
      setStatus("invalid");
      return;
    }

    fetch("/api/alertas/unsubscribe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    })
      .then(async (res) => {
        if (res.ok) {
          const data = await res.json();
          setEmail(data.email);
          setStatus("success");
        } else if (res.status === 404) {
          setStatus("invalid");
        } else {
          setStatus("error");
        }
      })
      .catch(() => setStatus("error"));
  }, []);

  return (
    <div className="mx-auto max-w-md px-4 py-12 text-center">
      <h1 className="text-2xl font-bold">Cancelar inscrição</h1>

      {status === "loading" && (
        <p className="mt-6 text-neutral-500">A processar…</p>
      )}

      {status === "success" && (
        <>
          <p className="mt-6 text-neutral-700 dark:text-neutral-300">
            Todos os seus alertas foram desactivados.
          </p>
          {email && (
            <p className="mt-2 text-sm text-neutral-500">
              ({email} já não receberá emails da Togga.)
            </p>
          )}
          <p className="mt-4 text-sm text-neutral-500">
            Pode reactivá-los a qualquer momento em{" "}
            <a href="/alertas" className="underline">/alertas</a>.
          </p>
        </>
      )}

      {status === "invalid" && (
        <p className="mt-6 text-red-600 dark:text-red-400">
          Link de cancelamento inválido ou expirado.
        </p>
      )}

      {status === "error" && (
        <p className="mt-6 text-red-600 dark:text-red-400">
          Erro ao processar. Tente novamente em alguns minutos ou{" "}
          <a href="/alertas" className="underline">gerir manualmente</a>.
        </p>
      )}

      <p className="mt-8">
        <Link href="/" className="text-sm text-neutral-500 underline">
          Voltar à Togga
        </Link>
      </p>
    </div>
  );
}
