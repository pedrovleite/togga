// Helpers de formatação de data_sessao com precisão variável.
//
// Alguns acordaos TC pre-2005 não publicam data específica no site —
// só o ano. Para esses, guardamos `data_sessao = YYYY-01-01` + flag
// `data_sessao_precisao = 'year_only'` (ver migration 020 + backfill_tc_null_dates).
// UI tem de respeitar esta distinção para não enganar o utilizador.

export type DataSessaoPrecisao = "exact" | "year_only";

export function formatDataSessaoShort(
  date: string | null,
  precisao?: DataSessaoPrecisao | null,
): string | null {
  if (!date) return null;
  if (precisao === "year_only") {
    return date.slice(0, 4);
  }
  return new Date(date).toLocaleDateString("pt-PT");
}

export function formatDataSessaoLong(
  date: string | null,
  precisao?: DataSessaoPrecisao | null,
): string | null {
  if (!date) return null;
  if (precisao === "year_only") {
    return date.slice(0, 4);
  }
  const [y, m, d] = date.split("-").map((s) => parseInt(s, 10));
  if (!y || !m || !d) return date;
  const meses = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
  ];
  return `${d} de ${meses[m - 1]} de ${y}`;
}
