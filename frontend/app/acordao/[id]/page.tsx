import Link from "next/link";
import { notFound } from "next/navigation";
import { api, type AcordaoDetail } from "../../lib/api";
import { DescritorBadge } from "../../components/descritor-badge";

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

  const meta = [
    { label: "Tribunal", value: acordao.tribunal_nome },
    { label: "Processo", value: acordao.processo },
    { label: "Data", value: acordao.data_sessao ? new Date(acordao.data_sessao).toLocaleDateString("pt-PT") : null },
    { label: "Relator", value: acordao.relator },
    { label: "Votacao", value: acordao.votacao },
    { label: "Meio Processual", value: acordao.meio_processual },
    { label: "Decisao", value: acordao.decisao_resumo },
    { label: "Area Tematica", value: acordao.area_tematica },
    { label: "Seccao", value: acordao.seccao },
  ].filter((m) => m.value);

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs font-semibold text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
              {acordao.tribunal}
            </span>
            <h1 className="text-xl font-bold">{acordao.processo}</h1>
          </div>
          {acordao.relator && (
            <p className="mt-1 text-sm text-neutral-500">
              Relator: {acordao.relator}
            </p>
          )}
        </div>
        {acordao.url_original && (
          <a
            href={acordao.url_original}
            target="_blank"
            rel="noopener noreferrer"
            className="shrink-0 rounded-md border border-neutral-200 px-3 py-1.5 text-xs font-medium text-neutral-600 transition hover:border-neutral-400 hover:text-foreground dark:border-neutral-700 dark:text-neutral-400"
          >
            Ver original na DGSI
          </a>
        )}
      </div>

      {/* Metadados */}
      <section className="mt-6 rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
        <div className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-3">
          {meta.map((m) => (
            <div key={m.label}>
              <span className="text-xs text-neutral-400">{m.label}</span>
              <p className="mt-0.5">{m.value}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Descritores */}
      {acordao.descritores.length > 0 && (
        <section className="mt-4 flex flex-wrap gap-1.5">
          {acordao.descritores.map((d) => (
            <DescritorBadge key={d} nome={d} />
          ))}
        </section>
      )}

      {/* Sumario */}
      {acordao.sumario && (
        <section className="mt-6">
          <h2 className="text-sm font-semibold text-neutral-500">Sumario</h2>
          <div className="mt-2 whitespace-pre-line text-sm leading-relaxed text-neutral-700 dark:text-neutral-300">
            {acordao.sumario}
          </div>
        </section>
      )}

      {/* Texto Integral */}
      {acordao.tem_texto_integral && acordao.texto_integral ? (
        <section className="mt-8">
          <h2 className="text-sm font-semibold text-neutral-500">
            Texto Integral
          </h2>
          <div className="mt-3 max-w-none whitespace-pre-line text-[15px] leading-[1.7] text-neutral-800 dark:text-neutral-200">
            {acordao.texto_integral}
          </div>
        </section>
      ) : (
        <section className="mt-8 rounded-lg border border-amber-200 bg-amber-50 p-4 dark:border-amber-800 dark:bg-amber-950">
          <p className="text-sm text-amber-800 dark:text-amber-200">
            Texto integral nao disponivel nesta base.{" "}
            {acordao.url_original && (
              <a
                href={acordao.url_original}
                target="_blank"
                rel="noopener noreferrer"
                className="underline"
              >
                Consultar o original na DGSI
              </a>
            )}
          </p>
        </section>
      )}

      {/* Legislacao */}
      {acordao.legislacao_nacional && (
        <section className="mt-6">
          <h2 className="text-sm font-semibold text-neutral-500">
            Legislacao Nacional
          </h2>
          <p className="mt-2 whitespace-pre-line text-sm text-neutral-600 dark:text-neutral-400">
            {acordao.legislacao_nacional}
          </p>
        </section>
      )}
    </div>
  );
}
