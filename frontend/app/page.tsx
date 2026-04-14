import Link from "next/link";
import { api, type Stats, type Tribunal } from "./lib/api";
import { SearchBar } from "./components/search-bar";

export default async function Home() {
  let stats: Stats | null = null;
  let tribunais: Tribunal[] = [];

  try {
    [stats, tribunais] = await Promise.all([
      api<Stats>("/stats"),
      api<Tribunal[]>("/tribunais"),
    ]);
  } catch {
    // API might not be running
  }

  return (
    <div className="flex flex-1 flex-col items-center justify-center px-4 py-24">
      <div className="w-full max-w-xl text-center">
        <h1 className="text-5xl font-bold tracking-tight">Togga</h1>
        <p className="mt-3 text-lg text-neutral-600 dark:text-neutral-400">
          Jurisprudência portuguesa, finalmente legível
        </p>

        <div className="mt-8">
          <SearchBar />
        </div>

        {stats && (
          <div className="mt-12 flex items-center justify-center gap-8 text-sm text-neutral-500">
            <div>
              <span className="block text-2xl font-semibold text-foreground">
                {stats.total_acordaos.toLocaleString("pt-PT")}
              </span>
              Acórdãos
            </div>
            <div className="h-8 w-px bg-neutral-200 dark:bg-neutral-700" />
            <div>
              <span className="block text-2xl font-semibold text-foreground">
                {stats.total_tribunais}
              </span>
              Tribunais
            </div>
            <div className="h-8 w-px bg-neutral-200 dark:bg-neutral-700" />
            <div>
              <span className="block text-2xl font-semibold text-foreground">
                {stats.total_descritores.toLocaleString("pt-PT")}
              </span>
              Descritores
            </div>
          </div>
        )}

        {tribunais.length > 0 && (
          <div className="mt-10 flex flex-wrap items-center justify-center gap-2">
            {tribunais.map((t) => (
              <Link
                key={t.codigo}
                href={`/tribunal/${t.codigo.toLowerCase()}`}
                className="rounded-full border border-neutral-200 px-3 py-1 text-xs font-medium text-neutral-600 transition hover:border-neutral-400 hover:text-foreground dark:border-neutral-700 dark:text-neutral-400 dark:hover:border-neutral-500"
              >
                {t.codigo}
                <span className="ml-1 text-neutral-400">
                  {t.total_acordaos.toLocaleString("pt-PT")}
                </span>
              </Link>
            ))}
          </div>
        )}

        <p className="mt-8 text-xs text-neutral-400">
          Experimente: responsabilidade civil, divórcio, contrato de trabalho
        </p>
      </div>
    </div>
  );
}
