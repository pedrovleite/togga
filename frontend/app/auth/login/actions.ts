"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface LoginState {
  error?: string;
  email?: string;
}

/** Extrai valor e Max-Age do cookie `session_token` de um header Set-Cookie. */
function parseSessionCookie(setCookies: string[]): { value: string; maxAge?: number } | null {
  for (const raw of setCookies) {
    const [pair, ...attrs] = raw.split(";");
    const eq = pair.indexOf("=");
    if (eq === -1 || pair.slice(0, eq).trim() !== "session_token") continue;
    const value = pair.slice(eq + 1).trim();
    let maxAge: number | undefined;
    for (const attr of attrs) {
      const [k, v] = attr.split("=").map((s) => s?.trim());
      if (k?.toLowerCase() === "max-age" && v) maxAge = parseInt(v, 10);
    }
    return { value, maxAge };
  }
  return null;
}

/**
 * Server action de login com progressive enhancement: sem JS o browser
 * faz POST nativo e isto corre no servidor — a app não depende do bundle
 * client-side para autenticar (incidente 2026-07-03: PC corporativo com
 * JS bloqueado não conseguia sequer ver o form funcional).
 */
export async function loginAction(
  _prev: LoginState,
  formData: FormData,
): Promise<LoginState> {
  const email = String(formData.get("email") ?? "").trim();
  const password = String(formData.get("password") ?? "");
  if (!email || !password) {
    return { error: "Preencha email e palavra-passe.", email };
  }

  let res: Response;
  try {
    res = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
      cache: "no-store",
    });
  } catch {
    return { error: "Erro de ligação ao servidor", email };
  }

  if (!res.ok) {
    let detail = "Erro ao entrar";
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") detail = data.detail;
    } catch { /* keep default */ }
    return { error: detail, email };
  }

  const session = parseSessionCookie(res.headers.getSetCookie());
  if (!session) {
    return { error: "Erro ao entrar", email };
  }

  // Espelha os atributos que a API usa (auth.py::set_cookie); secure
  // desligado só em dev, como na API.
  (await cookies()).set("session_token", session.value, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    ...(session.maxAge ? { maxAge: session.maxAge } : {}),
  });

  redirect("/");
}
