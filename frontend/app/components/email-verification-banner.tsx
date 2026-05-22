"use client";

import { useState } from "react";
import { useAuthMe } from "../lib/use-auth-me";

const API_URL = "/api";

export function EmailVerificationBanner() {
  const auth = useAuthMe();
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  // Não mostra: anonymous, loading, ou já verified
  if (auth.isLoading || !auth.isAuthenticated) return null;
  if (auth.data?.email_verified) return null;

  async function handleResend() {
    setSending(true);
    setMessage(null);
    try {
      const res = await fetch(`${API_URL}/auth/resend-verification`, {
        method: "POST",
        credentials: "include",
      });
      if (res.ok) {
        setMessage("Email enviado — verifica a tua caixa de entrada.");
      } else if (res.status === 429) {
        const data = await res.json();
        setMessage(data.detail || "Aguarda antes de pedir novo email.");
      } else {
        setMessage("Erro ao enviar. Tenta de novo.");
      }
    } catch {
      setMessage("Erro de ligação.");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="border-b border-amber-200 bg-amber-50 px-4 py-2 dark:border-amber-900 dark:bg-amber-950">
      <div className="mx-auto flex max-w-7xl flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-sm text-amber-900 dark:text-amber-200">
          {message ?? (
            <>
              <strong>Verifica o teu email.</strong>{" "}
              Algumas funcionalidades (alertas, subscrição) ficam disponíveis depois de verificares.
            </>
          )}
        </p>
        {!message && (
          <button
            onClick={handleResend}
            disabled={sending}
            className="self-start rounded-lg border border-amber-300 bg-white px-3 py-1 text-xs font-medium text-amber-800 transition hover:bg-amber-100 disabled:opacity-50 sm:self-auto dark:border-amber-800 dark:bg-amber-900 dark:text-amber-100 dark:hover:bg-amber-800"
          >
            {sending ? "A enviar..." : "Re-enviar email"}
          </button>
        )}
      </div>
    </div>
  );
}
