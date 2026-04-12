export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const { q } = await searchParams;
  const query = typeof q === "string" ? q : "";

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-2xl font-bold">
        {query ? `Resultados para: ${query}` : "Pesquisar"}
      </h1>

      {!query && (
        <p className="mt-4 text-neutral-500">
          Introduza um termo de pesquisa para encontrar acordaos.
        </p>
      )}

      {query && (
        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-4">
          {/* Filtros */}
          <aside className="lg:col-span-1">
            <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
              <h2 className="text-sm font-semibold text-neutral-500">
                Filtros
              </h2>
              <div className="mt-4 space-y-3">
                <div>
                  <h3 className="text-xs font-medium text-neutral-400">
                    Tribunal
                  </h3>
                  <p className="mt-1 text-sm text-neutral-500">
                    A carregar...
                  </p>
                </div>
                <div>
                  <h3 className="text-xs font-medium text-neutral-400">
                    Area Tematica
                  </h3>
                  <p className="mt-1 text-sm text-neutral-500">
                    A carregar...
                  </p>
                </div>
              </div>
            </div>
          </aside>

          {/* Resultados */}
          <div className="lg:col-span-3">
            <p className="text-sm text-neutral-500">A carregar resultados...</p>
            <div className="mt-4 space-y-4">
              {[1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800"
                >
                  <div className="h-4 w-3/4 rounded bg-neutral-100 dark:bg-neutral-800" />
                  <div className="mt-2 h-3 w-1/2 rounded bg-neutral-100 dark:bg-neutral-800" />
                  <div className="mt-3 space-y-1.5">
                    <div className="h-3 w-full rounded bg-neutral-50 dark:bg-neutral-900" />
                    <div className="h-3 w-5/6 rounded bg-neutral-50 dark:bg-neutral-900" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
