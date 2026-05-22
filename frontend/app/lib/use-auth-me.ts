"use client";

import { useEffect, useState } from "react";

/**
 * Shape of `GET /api/auth/me` 200 response.
 * Backend contract documented in api/routers/auth.py.
 */
export interface AuthMeData {
  id: number;
  email: string;
  nome: string;
  plano: "free" | "pro";
  plano_ativo_ate: string | null;
  is_admin: boolean;
  digest_hora?: number;
  email_verified?: boolean;
}

/**
 * Derived state for the rest of the app to consume.
 * `data` is null when anonymous or while loading.
 */
export interface AuthMeState {
  data: AuthMeData | null;
  isLoading: boolean;
  isAnonymous: boolean;
  isAuthenticated: boolean;
  isFree: boolean;
  isPro: boolean;
  isAdmin: boolean;
}

/**
 * Pure derivation from raw data → flags. Exported for unit testing.
 * `data == null` means anonymous (or still loading; caller distinguishes via isLoading).
 */
export function deriveAuthMeState(
  data: AuthMeData | null,
  isLoading: boolean,
): AuthMeState {
  const isAuthenticated = data !== null;
  const isAdmin = data?.is_admin === true;
  const isPro = data?.plano === "pro";
  const isFree = isAuthenticated && !isPro && !isAdmin;
  return {
    data,
    isLoading,
    isAnonymous: !isAuthenticated && !isLoading,
    isAuthenticated,
    isFree,
    isPro,
    isAdmin,
  };
}

// --- Module-level cache (shared across hook instances on the same page) ---
//
// First call kicks off a single fetch; later calls within CACHE_TTL_MS share
// the same Promise. After login/logout, callers must explicitly invalidate.

const CACHE_TTL_MS = 30_000;
let cachedPromise: Promise<AuthMeData | null> | null = null;
let cachedAt = 0;

async function doFetchAuthMe(): Promise<AuthMeData | null> {
  try {
    const res = await fetch("/api/auth/me", { credentials: "include" });
    if (!res.ok) return null;
    return (await res.json()) as AuthMeData;
  } catch {
    return null;
  }
}

function getAuthMe(): Promise<AuthMeData | null> {
  const now = Date.now();
  if (cachedPromise && now - cachedAt < CACHE_TTL_MS) return cachedPromise;
  cachedAt = now;
  cachedPromise = doFetchAuthMe();
  return cachedPromise;
}

/**
 * Drop the cached `/auth/me` response. Call this after login/logout so the
 * next render fetches fresh state.
 */
export function invalidateAuthMe(): void {
  cachedPromise = null;
  cachedAt = 0;
}

/**
 * React hook returning the current auth state.
 *
 * - Anonymous user (401): `isAnonymous: true`, `data: null`.
 * - Network failure: treated as anonymous (`isLoading: false`, `data: null`).
 * - Multiple components on the same page share a single underlying fetch.
 */
export function useAuthMe(): AuthMeState {
  const [data, setData] = useState<AuthMeData | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    getAuthMe().then((result) => {
      if (cancelled) return;
      setData(result);
      setIsLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  return deriveAuthMeState(data, isLoading);
}
