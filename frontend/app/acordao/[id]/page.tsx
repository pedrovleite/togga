import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { api, type AcordaoDetail } from "../../lib/api";
import { formatJuridicalText, formatSumario } from "../../lib/format-text";
import { DescritorBadge } from "../../components/descritor-badge";
import { DownloadButton } from "../../components/download-button";
import { CiteButton } from "../../components/cite-button";

export const dynamic = "force-dynamic";
import { NoteEditor } from "../../components/note-editor";
import { SaveToCollection } from "../../components/save-to-collection";
import { CitacoesCruzadas } from "../../components/citacoes-cruzadas";
import { BackToSearchLink } from "../../components/back-to-search-link";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  try {
    const a = await api<AcordaoDetail>(`/acordaos/${id}`);
    const desc = a.sumario ? a.sumario.slice(0, 160).replace(/\n/g, " ") : `Acórdão ${a.processo} do ${a.tribunal}`;
    return {
      title: `${a.processo} — ${a.tribunal} | Togga`,
      description: desc,
      openGraph: {
        title: `${a.processo} — ${a.tribunal}`,
        description: desc,
        type: "article",
        url: `/acordao/${id}`,
      },
    };
  } catch {
    return { title: "Acórdão | Togga" };
  }
}

export default async function AcordaoPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  let acordao: AcordaoDetail;
  try {
    acordao = await api<AcordaoDetail>(`/acordaos/${id}`);
  } catch {
    notFound();
  }

  const metaLeft = [
    { label: "Tribunal", value: acordao.tribunal_nome },
    { label: "Processo", value: acordao.processo },
    { label: "Data da Sessão", value: acordao.data_sessao ? new Date(acordao.data_sessao).toLocaleDateString("pt-PT", { year: "numeric", month: "long", day: "numeric" }) : null },
    { label: "Relator", value: acordao.relator },
  ].filter((m) => m.value);

  const metaRight = [
    { label: "Votação", value: acordao.votacao },
    { label: "Meio Processual", value: acordao.meio_processual },
    { label: "Decisão", value: acordao.decisao_resumo },
    { label: "Área Temática", value: acordao.area_tematica },
    { label: "Secção", value: acordao.seccao },
  ].filter((m) => m.value);

  const sumarioHtml = formatSumario(acordao.sumario);
  const textoHtml = formatJuridicalText(acordao.texto_integral);

  return (
    <main id="main-content" className="mx-auto max-w-3xl px-4 py-8">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              href={`/tribunal/${acordao.tribunal.toLowerCase()}`}
              className="shrink-0 rounded bg-neutral-900 px-2 py-0.5 text-xs font-semibold text-white transition hover:bg-neutral-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200 dark:focus-visible:ring-white"
            >
              {acordao.tribunal}
            </Link>
            <h1 className="text-xl font-bold tracking-tight break-words">
              {acordao.processo}
            </h1>
          </div>
          {acordao.relator && (
            <p className="mt-1.5 text-sm text-neutral-500">
              Relator: {acordao.relator}
              {acordao.data_sessao && (
                <span>
                  {" "}
                  ·{" "}
                  {new Date(acordao.data_sessao).toLocaleDateString("pt-PT")}
                </span>
              )}
            </p>
          )}
        </div>
        <div className="flex shrink-0 flex-wrap gap-2">
          <SaveToCollection acordaoId={id} />
          <CiteButton acordao={acordao} />
          <DownloadButton acordao={acordao} />
          {acordao.url_original && (
            <a
              href={acordao.url_original}
              target="_blank"
              rel="noopener noreferrer"
              aria-label="Ver acórdão original na DGSI (abre em nova janela)"
              className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border border-neutral-300 bg-white text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700 dark:focus-visible:ring-white h-11 w-11 sm:h-auto sm:w-auto sm:px-4 sm:py-2"
            >
              <svg
                className="h-4 w-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
                />
              </svg>
              <span className="hidden sm:inline">Ver original na DGSI</span>
            </a>
          )}
        </div>
      </div>

      {/* Metadados */}
      <section className="mt-6 rounded-xl border border-neutral-200 bg-neutral-50/50 p-5 dark:border-neutral-800 dark:bg-neutral-900/50">
        <div className="grid grid-cols-1 gap-x-8 gap-y-3 text-sm sm:grid-cols-2">
          <div className="space-y-3">
            {metaLeft.map((m) => (
              <div key={m.label}>
                <span className="text-[11px] font-medium uppercase tracking-wider text-neutral-500 dark:text-neutral-300">
                  {m.label}
                </span>
                <p className="mt-0.5 text-neutral-800 dark:text-neutral-200">
                  {m.value}
                </p>
              </div>
            ))}
          </div>
          <div className="space-y-3">
            {metaRight.map((m) => (
              <div key={m.label}>
                <span className="text-[11px] font-medium uppercase tracking-wider text-neutral-500 dark:text-neutral-300">
                  {m.label}
                </span>
                <p className="mt-0.5 text-neutral-800 dark:text-neutral-200">
                  {m.value}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Descritores */}
      {acordao.descritores.length > 0 && (
        <section className="mt-5 flex flex-wrap gap-1.5">
          {acordao.descritores.map((d) => (
            <DescritorBadge key={d} nome={d} />
          ))}
        </section>
      )}

      {/* Nota privada */}
      <NoteEditor acordaoId={id} />

      {/* Sumário */}
      {acordao.sumario && (
        <section className="mt-8" aria-labelledby="heading-sumario">
          <h2 id="heading-sumario" className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-neutral-500">
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
            Sumário
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
          </h2>
          <div
            className="mt-4 text-[15px] leading-relaxed text-neutral-700 dark:text-neutral-300"
            dangerouslySetInnerHTML={{ __html: sumarioHtml }}
          />
        </section>
      )}

      {/* Texto Integral */}
      {acordao.tem_texto_integral && textoHtml ? (
        <section className="mt-10" aria-labelledby="heading-texto-integral">
          <h2 id="heading-texto-integral" className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-neutral-500">
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
            Texto Integral
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
          </h2>
          <article
            className="mt-6 text-[15px] leading-[1.8] text-neutral-800 dark:text-neutral-200 [&_h3]:scroll-mt-20"
            dangerouslySetInnerHTML={{ __html: textoHtml }}
          />
        </section>
      ) : acordao.texto_integral_unavailable ? (
        <section className="mt-10 rounded-xl border border-neutral-200 bg-neutral-50 p-5 dark:border-neutral-800 dark:bg-neutral-900/50">
          <p className="text-sm text-neutral-600 dark:text-neutral-300">
            A DGSI não publica texto integral para este acórdão — apenas
            sumário e/ou decisão. É frequente em acórdãos do Tribunal
            Constitucional e em decisões antigas do STA.{" "}
            {acordao.url_original && (
              <a
                href={acordao.url_original}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium underline"
              >
                Ver original na DGSI
              </a>
            )}
          </p>
        </section>
      ) : (
        <section className="mt-10 rounded-xl border border-amber-200 bg-amber-50 p-5 dark:border-amber-900 dark:bg-amber-950/50">
          <p className="text-sm text-amber-800 dark:text-amber-200">
            Texto integral ainda não indexado na Togga.{" "}
            {acordao.url_original && (
              <a
                href={acordao.url_original}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium underline"
              >
                Consultar o original na DGSI
              </a>
            )}
          </p>
        </section>
      )}

      {/* Legislação */}
      {acordao.legislacao_nacional && (
        <section className="mt-8" aria-labelledby="heading-legislacao">
          <h2 id="heading-legislacao" className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-neutral-500">
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
            Legislação Nacional
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
          </h2>
          <p className="mt-4 whitespace-pre-line text-sm text-neutral-600 dark:text-neutral-300">
            {acordao.legislacao_nacional}
          </p>
        </section>
      )}

      {/* Jurisprudência */}
      {acordao.jurisprudencia_nacional && (
        <section className="mt-6" aria-labelledby="heading-jurisprudencia">
          <h2 id="heading-jurisprudencia" className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-neutral-500">
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
            Jurisprudência Nacional
            <span aria-hidden="true" className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
          </h2>
          <p className="mt-4 whitespace-pre-line text-sm text-neutral-600 dark:text-neutral-300">
            {acordao.jurisprudencia_nacional}
          </p>
        </section>
      )}

      {/* Citações cruzadas */}
      <CitacoesCruzadas acordaoId={id} />

      {/* Back link */}
      <div className="mt-12 border-t border-neutral-200 pt-6 dark:border-neutral-800">
        <BackToSearchLink />
      </div>

      {/* JSON-LD */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify({
            "@context": "https://schema.org",
            "@type": "LegalCase",
            name: acordao.processo,
            description: acordao.sumario?.slice(0, 300),
            datePublished: acordao.data_sessao,
            author: { "@type": "Organization", name: acordao.tribunal_nome },
            url: `/acordao/${id}`,
          }),
        }}
      />
    </main>
  );
}
