// Server components: call API directly
// Client components: use /api prefix (proxied by Next.js rewrites)
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const CLIENT_API_URL = "/api";

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

/**
 * Server-side API call that forwards the browser's cookies.
 * Use in server components that need authenticated context.
 */
export class RateLimitError extends Error {
  limite: number;
  verifyEmail: boolean;
  constructor(limite = 3, verifyEmail = false) {
    super("rate_limit");
    this.limite = limite;
    this.verifyEmail = verifyEmail;
  }
}

export async function apiWithCookies<T>(
  path: string,
  cookieHeader: string,
  forwardedFor?: string | null,
): Promise<T> {
  // forwardedFor: IP real do visitante (header x-forwarded-for posto
  // pelo nginx). Sem isto, chamadas SSR chegam à API com o IP do
  // container do frontend e todos os anónimos partilham o rate limit.
  const res = await fetch(`${API_URL}${path}`, {
    cache: "no-store",
    headers: {
      Cookie: cookieHeader,
      ...(forwardedFor ? { "X-Forwarded-For": forwardedFor } : {}),
    },
  });
  if (res.status === 429) {
    let limite = 3;
    let verifyEmail = false;
    try {
      const body = await res.json();
      // FastAPI: detail pode ser string ou dict (rate-limit dependency mete dict)
      if (body?.detail && typeof body.detail === "object") {
        if (typeof body.detail.limite === "number") limite = body.detail.limite;
        if (typeof body.detail.verify_email === "boolean") verifyEmail = body.detail.verify_email;
      }
    } catch { /* keep defaults */ }
    throw new RateLimitError(limite, verifyEmail);
  }
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

// Types

export interface Stats {
  total_acordaos: number;
  total_tribunais: number;
  total_descritores: number;
  total_relatores: number;
  ultimo_acordao: string | null;
  acordaos_por_ano: { ano: number; total: number }[];
  por_tribunal: { tribunal: string; total: number }[];
}

export interface SearchFacets {
  tribunais: Record<string, number>;
  areas: Record<string, number>;
}

export interface AcordaoSummary {
  id: string;
  processo: string;
  tribunal: string;
  data_sessao: string | null;
  data_sessao_precisao?: "exact" | "year_only";
  sumario: string | null;
  relator: string | null;
  area_tematica: string | null;
  decisao_resumo: string | null;
  descritores: string[];
  meio_processual: string | null;
  url_original: string | null;
  highlights: Record<string, string>;
  // True quando o user pesquisou com aspas (phrase search nativa) e o
  // doc contém a frase exacta. Renderizamos badge subtil.
  phrase_match?: boolean;
}

export interface SearchResponse {
  total: number;
  page: number;
  per_page: number;
  query: string;
  facets: SearchFacets;
  results: AcordaoSummary[];
  // Quando user pesquisou com aspas e 0 hits, backend sugere a versão
  // sem aspas para tentar como bag-of-words.
  suggestion_strip_quotes?: string | null;
}

export interface AcordaoDetail {
  id: string;
  processo: string;
  tribunal: string;
  tribunal_nome: string;
  data_sessao: string | null;
  data_sessao_precisao?: "exact" | "year_only";
  relator: string | null;
  votacao: string | null;
  meio_processual: string | null;
  decisao_resumo: string | null;
  area_tematica: string | null;
  seccao: string | null;
  sumario: string | null;
  texto_integral: string | null;
  tem_texto_integral: boolean;
  texto_integral_unavailable?: boolean;
  descritores: string[];
  legislacao_nacional: string | null;
  jurisprudencia_nacional: string | null;
  url_original: string | null;
}

export interface Tribunal {
  codigo: string;
  nome: string;
  total_acordaos: number;
  primeiro_acordao: string | null;
  ultimo_acordao: string | null;
}

export interface TribunalDetail {
  codigo: string;
  nome: string;
  total_acordaos: number;
  top_relatores: { nome: string; total: number }[];
  top_descritores: { nome: string; total: number }[];
}
