import { cookies } from "next/headers";
import Link from "next/link";
import { Suspense } from "react";
import { apiWithCookies, RateLimitError, type SearchResponse } from "../lib/api";
import { formatDataSessaoShort } from "../lib/format-date";
import { SearchBar } from "../components/search-bar";
import { DescritorBadge } from "../components/descritor-badge";
import { Pagination } from "../components/pagination";
import { YearRangeSlider } from "../components/year-range-slider";

export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const params = await searchParams;
  const query = typeof params.q === "string" ? params.q : "";
  const page = typeof params.page === "string" ? parseInt(params.page) || 1 : 1;
  const tribunal =
    typeof params.tribunal === "string"
      ? params.tribunal.split(",")
      : Array.isArray(params.tribunal)
        ? params.tribunal
        : undefined;
  const sort = typeof params.sort === "string" ? params.sort : "relevance";
  const match = typeof params.match === "string" ? params.match : "any";
  // Year range filter via slider. Vazio = sem filtro.
  const yearDe = typeof params.year_de === "string" ? parseInt(params.year_de) : undefined;
  const yearAte = typeof params.year_ate === "string" ? parseInt(params.year_ate) : undefined;

  if (!query) {
    return (
      <div className="mx-auto max-w-xl px-4 py-24 text-center">
        <h1 className="text-2xl font-bold">Pesquisar</h1>
        <div className="mt-6">
          <SearchBar showTribunais />
        </div>
      </div>
    );
  }

  let data: SearchResponse | null = null;
  let rateLimited = false;
  let rateLimite = 3;
  let rateVerifyEmail = false;
  try {
    const cookieStore = await cookies();
    const cookieHeader = cookieStore.toString();

    const qs = new URLSearchParams();
    qs.set("q", query);
    qs.set("page", String(page));
    qs.set("per_page", "20");
    qs.set("sort", sort);
    qs.set("match", match);
    if (tribunal) tribunal.forEach((t) => qs.append("tribunal", t));
    // Year range → data_de/data_ate full-year ISO strings (jan 1 a dec 31).
    if (yearDe && !Number.isNaN(yearDe)) qs.set("data_de", `${yearDe}-01-01`);
    if (yearAte && !Number.isNaN(yearAte)) qs.set("data_ate", `${yearAte}-12-31`);
    data = await apiWithCookies<SearchResponse>(`/search?${qs.toString()}`, cookieHeader);
  } catch (e) {
    if (e instanceof RateLimitError) {
      rateLimited = true;
      rateLimite = e.limite;
      rateVerifyEmail = e.verifyEmail;
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-6">
        <SearchBar defaultValue={query} autoFocus={false} showTribunais />
      </div>

      {rateLimited && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-center dark:border-amber-800 dark:bg-amber-950">
          <p className="font-medium text-amber-800 dark:text-amber-200">
            Atingiu o limite de {rateLimite} pesquisa{rateLimite === 1 ? "" : "s"} diária{rateLimite === 1 ? "" : "s"}
          </p>
          {rateVerifyEmail ? (
            <>
              <p className="mt-2 text-sm text-amber-700 dark:text-amber-300">
                Verifica o teu email para subir o limite para 3 pesquisas/dia. Ou subscreve Pro para pesquisas ilimitadas.
              </p>
              <p className="mt-3 text-sm text-amber-700 dark:text-amber-300">
                Verifica o email enviado para a tua conta — clica no link &quot;Verificar email&quot;.
              </p>
            </>
          ) : (
            <p className="mt-2 text-sm text-amber-700 dark:text-amber-300">
              O limite renova à meia-noite. Para pesquisas ilimitadas, subscreva o plano Pro.
            </p>
          )}
          <Link
            href="/pro"
            className="mt-4 inline-block rounded-lg bg-amber-600 px-6 py-2 text-sm font-medium text-white transition hover:bg-amber-500"
          >
            Ver plano Pro
          </Link>
        </div>
      )}

      {!data && !rateLimited && (
        <p className="text-neutral-500">
          Erro ao carregar resultados. Verifique que a API está a correr.
        </p>
      )}

      {data && (
        <>
          <p className="text-sm text-neutral-500">
            {data.total.toLocaleString("pt-PT")}{" "}resultados para &ldquo;{data.query}&rdquo;
            {sort === "relevance" && " (ordenados por relevância)"}
            {sort === "date" && " (mais recentes primeiro)"}
            {sort === "date_asc" && " (mais antigos primeiro)"}
          </p>

          <div className="mt-4 flex flex-wrap items-center gap-4 text-xs">
            <div className="flex gap-2">
              <Link
                href={`/search?q=${encodeURIComponent(query)}&sort=relevance&match=${match}${tribunal ? `&tribunal=${tribunal.join(",")}` : ""}`}
                className={`rounded-full px-3 py-1 transition ${sort === "relevance" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border border-neutral-200 text-neutral-500 hover:border-neutral-400 dark:border-neutral-700"}`}
              >
                Mais relevantes
              </Link>
              <Link
                href={`/search?q=${encodeURIComponent(query)}&sort=date&match=${match}${tribunal ? `&tribunal=${tribunal.join(",")}` : ""}`}
                className={`rounded-full px-3 py-1 transition ${sort === "date" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border border-neutral-200 text-neutral-500 hover:border-neutral-400 dark:border-neutral-700"}`}
              >
                Mais recentes
              </Link>
              <Link
                href={`/search?q=${encodeURIComponent(query)}&sort=date_asc&match=${match}${tribunal ? `&tribunal=${tribunal.join(",")}` : ""}`}
                className={`rounded-full px-3 py-1 transition ${sort === "date_asc" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border border-neutral-200 text-neutral-500 hover:border-neutral-400 dark:border-neutral-700"}`}
              >
                Mais antigos
              </Link>
            </div>

            <div className="h-4 w-px bg-neutral-200 dark:bg-neutral-700" />

            <div className="flex gap-2">
              <Link
                href={`/search?q=${encodeURIComponent(query)}&sort=${sort}&match=any`}
                className={`rounded-full px-3 py-1 transition ${match === "any" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border border-neutral-200 text-neutral-500 hover:border-neutral-400 dark:border-neutral-700"}`}
                title="Resultados com qualquer termo (OR)"
              >
                Qualquer termo
              </Link>
              <Link
                href={`/search?q=${encodeURIComponent(query)}&sort=${sort}&match=all`}
                className={`rounded-full px-3 py-1 transition ${match === "all" ? "bg-neutral-900 text-white dark:bg-white dark:text-neutral-900" : "border border-neutral-200 text-neutral-500 hover:border-neutral-400 dark:border-neutral-700"}`}
                title="Apenas resultados com todos os termos (AND)"
              >
                Todos os termos
              </Link>
            </div>
          </div>

          <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-4">
            {/* Filtros */}
            <aside className="lg:col-span-1 space-y-4">
              <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
                <YearRangeSlider initialFrom={yearDe} initialTo={yearAte} />
              </div>
              <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
                <h2 className="text-sm font-semibold text-neutral-500">
                  Tribunal
                </h2>
                <div className="mt-2 space-y-1">
                  {Object.entries(data.facets.tribunais)
                    .sort(([, a], [, b]) => b - a)
                    .map(([code, count]) => (
                      <Link
                        key={code}
                        href={`/search?q=${encodeURIComponent(query)}&tribunal=${code}&sort=${sort}`}
                        className={`flex items-center justify-between rounded px-2 py-1 text-sm transition hover:bg-neutral-50 dark:hover:bg-neutral-800 ${
                          tribunal?.includes(code)
                            ? "bg-neutral-100 font-medium dark:bg-neutral-800"
                            : "text-neutral-600 dark:text-neutral-400"
                        }`}
                      >
                        <span>{code}</span>
                        <span className="text-xs text-neutral-400">
                          {count}
                        </span>
                      </Link>
                    ))}
                </div>

              </div>
            </aside>

            {/* Resultados */}
            <div className="lg:col-span-3">
              <div className="space-y-4">
                {data.results.map((r) => (
                  <article
                    key={r.id}
                    className="rounded-lg border border-neutral-200 p-4 transition hover:border-neutral-300 dark:border-neutral-800 dark:hover:border-neutral-700"
                  >
                    <div className="flex items-start gap-2">
                      <span className="inline-flex shrink-0 rounded bg-neutral-100 px-1.5 py-0.5 text-[11px] font-semibold text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
                        {r.tribunal}
                      </span>
                      <Link
                        href={`/acordao/${r.id}`}
                        className="min-w-0 flex-1 break-words text-sm font-semibold leading-snug text-foreground hover:underline"
                      >
                        {r.processo}
                      </Link>
                      {r.data_sessao && (
                        <span className="shrink-0 text-xs text-neutral-400">
                          {formatDataSessaoShort(r.data_sessao, r.data_sessao_precisao)}
                        </span>
                      )}
                    </div>

                    {r.phrase_match && (
                      <div className="mt-1.5">
                        <span
                          className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-1.5 py-0.5 text-[10px] font-medium text-emerald-700 ring-1 ring-emerald-200 dark:bg-emerald-950 dark:text-emerald-300 dark:ring-emerald-900"
                          title="A frase exacta da pesquisa aparece neste acórdão"
                        >
                          frase exacta
                        </span>
                      </div>
                    )}

                    {r.relator && (
                      <p className="mt-1 text-xs text-neutral-500">
                        Relator: {r.relator}
                        {r.decisao_resumo && ` · ${r.decisao_resumo}`}
                      </p>
                    )}

                    {/* Descritores têm prioridade sobre o sumário (#207):
                        renderizados antes, na ordem do acórdão, até 20.
                        Cap de 20 evita cards gigantes no mobile sem reordenar
                        nem destacar matches (decisão de produto c/ Mariana). */}
                    {r.descritores.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1">
                        {r.descritores.slice(0, 20).map((d) => (
                          <DescritorBadge key={d} nome={d} />
                        ))}
                      </div>
                    )}

                    {r.highlights.sumario ? (
                      <p
                        className="mt-2 line-clamp-3 text-sm text-neutral-600 dark:text-neutral-400"
                        dangerouslySetInnerHTML={{
                          __html: r.highlights.sumario,
                        }}
                      />
                    ) : (
                      r.sumario && (
                        <p className="mt-2 line-clamp-3 text-sm text-neutral-600 dark:text-neutral-400">
                          {r.sumario.slice(0, 300)}
                          {r.sumario.length > 300 && "..."}
                        </p>
                      )
                    )}
                  </article>
                ))}
              </div>

              {data.results.length === 0 && (
                <>
                  {data.suggestion_strip_quotes ? (
                    <div className="rounded-lg border border-neutral-200 bg-neutral-50 p-4 dark:border-neutral-800 dark:bg-neutral-900">
                      <p className="text-sm text-neutral-700 dark:text-neutral-300">
                        Nenhum acórdão tem esta frase exacta.
                      </p>
                      <Link
                        href={`/search?q=${encodeURIComponent(data.suggestion_strip_quotes)}&sort=${sort}&match=${match}${tribunal ? `&tribunal=${tribunal.join(",")}` : ""}`}
                        className="mt-3 inline-flex items-center gap-2 rounded-md bg-neutral-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-neutral-700 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
                      >
                        Tentar sem aspas
                        <span className="text-neutral-400 dark:text-neutral-500">→</span>
                      </Link>
                      <p className="mt-2 text-xs text-neutral-500">
                        Pesquisa &ldquo;{data.suggestion_strip_quotes}&rdquo; como termos soltos.
                      </p>
                    </div>
                  ) : (
                    <p className="text-neutral-500">
                      Nenhum resultado encontrado. Tente termos diferentes.
                    </p>
                  )}
                </>
              )}

              <Suspense>
                <Pagination
                  total={data.total}
                  page={data.page}
                  perPage={data.per_page}
                />
              </Suspense>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
