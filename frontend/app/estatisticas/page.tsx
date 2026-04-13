import { api, type Stats, type Tribunal } from "../lib/api";

export default async function EstatisticasPage() {
  let stats: Stats | null = null;
  let tribunais: Tribunal[] = [];

  try {
    [stats, tribunais] = await Promise.all([
      api<Stats>("/stats"),
      api<Tribunal[]>("/tribunais"),
    ]);
  } catch {
    // API error
  }

  if (!stats) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center text-neutral-500">
        Erro ao carregar estatísticas.
      </div>
    );
  }

  const maxTribunal = Math.max(...tribunais.map((t) => t.total_acordaos), 1);
  const maxAno = Math.max(...stats.acordaos_por_ano.map((a) => a.total), 1);

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-2xl font-bold">Estatísticas</h1>
      <p className="mt-1 text-sm text-neutral-500">
        Dados atualizados em tempo real
      </p>

      {/* Summary cards */}
      <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-4">
        {[
          { label: "Acórdãos", value: stats.total_acordaos },
          { label: "Tribunais", value: stats.total_tribunais },
          { label: "Descritores", value: stats.total_descritores },
          { label: "Relatores", value: stats.total_relatores },
        ].map((s) => (
          <div
            key={s.label}
            className="rounded-xl border border-neutral-200 p-4 text-center dark:border-neutral-800"
          >
            <p className="text-2xl font-bold">
              {s.value.toLocaleString("pt-PT")}
            </p>
            <p className="mt-0.5 text-xs text-neutral-500">{s.label}</p>
          </div>
        ))}
      </div>

      {/* Bar chart — por tribunal */}
      {tribunais.length > 0 && (
        <section className="mt-10">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400">
            Acórdãos por tribunal
          </h2>
          <div className="mt-4 space-y-2">
            {tribunais.map((t) => (
              <div key={t.codigo} className="flex items-center gap-3">
                <span className="w-12 shrink-0 text-right text-xs font-medium text-neutral-600 dark:text-neutral-400">
                  {t.codigo}
                </span>
                <div className="flex-1">
                  <div
                    className="h-6 rounded bg-neutral-900 dark:bg-white"
                    style={{
                      width: `${(t.total_acordaos / maxTribunal) * 100}%`,
                      minWidth: "2px",
                    }}
                  />
                </div>
                <span className="w-16 shrink-0 text-xs text-neutral-500">
                  {t.total_acordaos.toLocaleString("pt-PT")}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Bar chart — por ano */}
      {stats.acordaos_por_ano.length > 0 && (
        <section className="mt-10">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400">
            Acórdãos por ano
          </h2>
          <div className="mt-4 space-y-2">
            {stats.acordaos_por_ano.map((a) => (
              <div key={a.ano} className="flex items-center gap-3">
                <span className="w-12 shrink-0 text-right text-xs font-medium text-neutral-600 dark:text-neutral-400">
                  {a.ano}
                </span>
                <div className="flex-1">
                  <div
                    className="h-6 rounded bg-amber-500"
                    style={{
                      width: `${(a.total / maxAno) * 100}%`,
                      minWidth: "2px",
                    }}
                  />
                </div>
                <span className="w-16 shrink-0 text-xs text-neutral-500">
                  {a.total.toLocaleString("pt-PT")}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Last update */}
      {stats.ultimo_acordao && (
        <p className="mt-10 text-xs text-neutral-400">
          Último acórdão indexado:{" "}
          {new Date(stats.ultimo_acordao).toLocaleDateString("pt-PT", {
            year: "numeric",
            month: "long",
            day: "numeric",
          })}
        </p>
      )}
    </div>
  );
}
