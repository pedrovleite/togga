"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const API_URL = "/api";

type Status = "loading" | "success" | "invalid" | "no-token" | "error";

export default function VerifyEmailPage() {
  const [status, setStatus] = useState<Status>("loading");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token");
    if (!token) {
      setStatus("no-token");
      return;
    }

    fetch(`${API_URL}/auth/verify-email`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    })
      .then((res) => {
        if (res.ok) setStatus("success");
        else if (res.status === 400) setStatus("invalid");
        else setStatus("error");
      })
      .catch(() => setStatus("error"));
  }, []);

  return (
    <div className="flex flex-1 items-center justify-center px-4 py-16">
      <div className="w-full max-w-sm text-center">
        <h1 className="text-2xl font-bold">Verificação de email</h1>

        {status === "loading" && (
          <p className="mt-6 text-neutral-500">A verificar…</p>
        )}

        {status === "success" && (
          <>
            <p className="mt-6 text-neutral-700 dark:text-neutral-300">
              Email verificado com sucesso ✅
            </p>
            <p className="mt-2 text-sm text-neutral-500">
              Já podes criar alertas e usar todas as funcionalidades.
            </p>
            <Link
              href="/"
              className="mt-6 inline-block rounded-lg bg-neutral-900 px-4 py-2 text-sm font-medium text-white dark:bg-white dark:text-neutral-900"
            >
              Voltar à Togga
            </Link>
          </>
        )}

        {status === "no-token" && (
          <p className="mt-6 text-red-600 dark:text-red-400">
            Link inválido — sem token.
          </p>
        )}

        {status === "invalid" && (
          <>
            <p className="mt-6 text-red-600 dark:text-red-400">
              Token inválido ou expirado (1×24h).
            </p>
            <p className="mt-3 text-sm text-neutral-500">
              Pede um novo email de verificação na tua conta.
            </p>
            <Link
              href="/auth/login"
              className="mt-4 inline-block text-sm font-medium underline"
            >
              Ir para o login
            </Link>
          </>
        )}

        {status === "error" && (
          <p className="mt-6 text-red-600 dark:text-red-400">
            Erro ao verificar. Tenta de novo em alguns minutos.
          </p>
        )}
      </div>
    </div>
  );
}
