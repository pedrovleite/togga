"use client";

import Link from "next/link";
import { useActionState } from "react";
import { usePublicConfig } from "../../lib/use-config";
import { loginAction, type LoginState } from "./actions";

const initialState: LoginState = {};

export default function LoginPage() {
  const config = usePublicConfig();
  // Server action com progressive enhancement: com JS dá erros inline e
  // pending state; sem JS o browser faz POST nativo e a action corre na
  // mesma (o login não depende do bundle client-side).
  const [state, formAction, pending] = useActionState(loginAction, initialState);

  return (
    <div className="flex flex-1 items-center justify-center px-4 py-16">
      <div className="w-full max-w-sm">
        <h1 className="text-2xl font-bold">Entrar</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Aceda à sua conta Togga
        </p>

        {state.error && (
          <p className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">
            {state.error}
          </p>
        )}

        <form action={formAction} className="mt-6 space-y-4">
          <div>
            <label
              htmlFor="email"
              className="block text-sm font-medium text-neutral-700 dark:text-neutral-300"
            >
              Email
            </label>
            <input
              id="email"
              name="email"
              type="email"
              defaultValue={state.email}
              required
              className="mt-1 w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500 focus:ring-2 focus:ring-neutral-200 dark:border-neutral-700 dark:bg-neutral-900 dark:focus:ring-neutral-800"
              placeholder="seu@email.pt"
            />
          </div>
          <div>
            <label
              htmlFor="password"
              className="block text-sm font-medium text-neutral-700 dark:text-neutral-300"
            >
              Palavra-passe
            </label>
            <input
              id="password"
              name="password"
              type="password"
              required
              minLength={8}
              className="mt-1 w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500 focus:ring-2 focus:ring-neutral-200 dark:border-neutral-700 dark:bg-neutral-900 dark:focus:ring-neutral-800"
            />
          </div>
          <button
            type="submit"
            disabled={pending}
            className="w-full rounded-lg bg-neutral-900 py-2.5 text-sm font-medium text-white transition hover:bg-neutral-700 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
          >
            {pending ? "A entrar..." : "Entrar"}
          </button>
        </form>

        <p className="mt-4 text-center text-sm text-neutral-500">
          <Link
            href="/auth/forgot-password"
            className="hover:text-foreground hover:underline"
          >
            Esqueci-me da password
          </Link>
        </p>

        <p className="mt-4 text-center text-sm text-neutral-500">
          Ainda não tem conta?{" "}
          <Link
            href="/auth/register"
            className="font-medium text-foreground hover:underline"
          >
            Registar
          </Link>
        </p>
        {config?.beta_mode && (
          <p className="mt-1 text-center text-xs text-neutral-400">
            Subscrição Pro indisponível durante o beta privado.
          </p>
        )}
      </div>
    </div>
  );
}
