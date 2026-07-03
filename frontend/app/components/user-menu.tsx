"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const API_URL = "/api";

interface User {
  id: number;
  email: string;
  nome: string;
  plano: string;
  is_admin: boolean;
}

export function UserMenu() {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_URL}/auth/me`, { credentials: "include" })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setUser(data))
      .catch(() => null)
      .finally(() => setLoading(false));
  }, [pathname]);

  async function handleLogout() {
    await fetch(`${API_URL}/auth/logout`, {
      method: "POST",
      credentials: "include",
    });
    setUser(null);
    router.refresh();
  }

  // Estado loading (que é também o HTML do SSR) renderiza os links de
  // logged-out em vez de placeholder vazio: se o JS nunca correr
  // (browser antigo, proxy corporativo a bloquear chunks — incidente
  // 2026-07-03), o "Entrar" tem de existir na mesma. Users autenticados
  // vêem um flash breve destes links até o /auth/me responder.
  if (loading || !user) {
    return (
      <div className="flex items-center gap-3">
        <Link
          href="/auth/login"
          className="text-sm text-neutral-600 hover:text-foreground dark:text-neutral-400"
        >
          Entrar
        </Link>
        <Link
          href="/pro"
          className="rounded-md bg-neutral-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-neutral-700 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
        >
          Pro
        </Link>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2 sm:gap-3">
      {user.is_admin && (
        <Link
          href="/admin"
          className="rounded bg-violet-100 px-1.5 py-0.5 text-[10px] font-bold text-violet-700 hover:bg-violet-200 dark:bg-violet-900 dark:text-violet-300 dark:hover:bg-violet-800"
        >
          ADMIN
        </Link>
      )}
      {/* Nome só em desktop — em mobile é redundante (o user sabe quem é)
          e ocupa espaço que faz "Sair" cortar. */}
      <span className="hidden text-sm text-neutral-600 sm:inline dark:text-neutral-400">
        {user.nome || user.email.split("@")[0]}
      </span>
      {user.plano === "pro" && (
        <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-700 dark:bg-amber-900 dark:text-amber-300">
          PRO
        </span>
      )}
      <button
        onClick={handleLogout}
        className="text-sm text-neutral-500 hover:text-foreground"
      >
        Sair
      </button>
    </div>
  );
}
