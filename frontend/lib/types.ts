export interface Acordao {
  id: number;
  tribunal: string;
  tribunal_nome: string;
  processo: string;
  data_sessao: string;
  relator: string;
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
  legislacao_citada: { referencia: string; diploma: string | null }[];
  url_original: string;
}

export interface AcordaoSummary {
  id: number;
  tribunal: string;
  processo: string;
  data_sessao: string;
  relator: string;
  area_tematica: string | null;
  decisao_resumo: string | null;
  descritores: string[];
  sumario_highlight: string;
  texto_highlight: string;
  url_original: string;
}

export interface SearchResponse {
  total: number;
  page: number;
  per_page: number;
  query: string;
  facets: {
    tribunal: Record<string, number>;
    area_tematica: Record<string, number>;
  };
  results: AcordaoSummary[];
}

export interface Tribunal {
  codigo: string;
  nome: string;
  total: number;
  primeiro: string | null;
  ultimo: string | null;
}

export interface Stats {
  total_acordaos: number;
  total_tribunais: number;
  total_descritores: number;
  ultimo_acordao: string | null;
  por_tribunal: Tribunal[];
}

export interface User {
  id: number;
  email: string;
  nome: string | null;
  plano: "free" | "pro";
  pesquisas_hoje: number;
  plano_ativo_ate: string | null;
}
