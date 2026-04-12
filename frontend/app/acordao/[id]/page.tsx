export default async function AcordaoPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <p className="text-sm text-neutral-500">Acordao</p>
      <h1 className="mt-1 text-2xl font-bold">Acordao #{id}</h1>

      <div className="mt-6 space-y-6">
        {/* Metadados */}
        <section className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
          <h2 className="text-sm font-semibold text-neutral-500">Metadados</h2>
          <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
            <div>
              <span className="text-neutral-400">Tribunal</span>
              <p className="mt-0.5">A carregar...</p>
            </div>
            <div>
              <span className="text-neutral-400">Processo</span>
              <p className="mt-0.5">A carregar...</p>
            </div>
            <div>
              <span className="text-neutral-400">Relator</span>
              <p className="mt-0.5">A carregar...</p>
            </div>
            <div>
              <span className="text-neutral-400">Data</span>
              <p className="mt-0.5">A carregar...</p>
            </div>
          </div>
        </section>

        {/* Sumario */}
        <section className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
          <h2 className="text-sm font-semibold text-neutral-500">Sumario</h2>
          <p className="mt-3 text-sm text-neutral-600 dark:text-neutral-400">
            A carregar...
          </p>
        </section>

        {/* Texto Integral */}
        <section className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
          <h2 className="text-sm font-semibold text-neutral-500">
            Texto Integral
          </h2>
          <p className="mt-3 text-sm text-neutral-600 dark:text-neutral-400">
            A carregar...
          </p>
        </section>
      </div>
    </div>
  );
}
