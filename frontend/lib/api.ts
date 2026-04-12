import type { SearchResponse, Acordao, Tribunal, Stats } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchAPI<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    credentials: "include",
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || res.statusText);
  }
  return res.json();
}

export const api = {
  search: (params: URLSearchParams) =>
    fetchAPI<SearchResponse>(`/search?${params}`),
  getAcordao: (id: number) => fetchAPI<Acordao>(`/acordaos/${id}`),
  getTribunais: () => fetchAPI<Tribunal[]>("/tribunais"),
  getStats: () => fetchAPI<Stats>("/stats"),
  getDescritores: (q: string) =>
    fetchAPI<{ nome: string; total: number }[]>(`/descritores?q=${q}`),
};

export default api;
