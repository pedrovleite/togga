export default async function TribunalPage({
  params,
}: {
  params: Promise<{ codigo: string }>;
}) {
  const { codigo } = await params;

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <p className="text-sm text-neutral-500">Tribunal</p>
      <h1 className="mt-1 text-2xl font-bold">Tribunal {codigo.toUpperCase()}</h1>

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
          <span className="text-sm text-neutral-400">Total de acordaos</span>
          <p className="mt-1 text-2xl font-semibold">--</p>
        </div>
        <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
          <span className="text-sm text-neutral-400">Primeiro acordao</span>
          <p className="mt-1 text-2xl font-semibold">--</p>
        </div>
        <div className="rounded-lg border border-neutral-200 p-4 dark:border-neutral-800">
          <span className="text-sm text-neutral-400">Ultimo acordao</span>
          <p className="mt-1 text-2xl font-semibold">--</p>
        </div>
      </div>

      <div className="mt-8">
        <h2 className="text-lg font-semibold">Acordaos recentes</h2>
        <p className="mt-2 text-sm text-neutral-500">A carregar...</p>
      </div>
    </div>
  );
}
