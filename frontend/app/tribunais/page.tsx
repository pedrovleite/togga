import Link from "next/link";
import { api } from "../lib/api";

export const dynamic = "force-dynamic";

interface Tribunal {
  codigo: string;
  nome: string;
  total_acordaos: number;
  primeiro_acordao: string | null;
  ultimo_acordao: string | null;
}

export default async function TribunaisPage() {
  let tribunais: Tribunal[] = [];
  try {
    tribunais = await api<Tribunal[]>("/tribunais");
  } catch {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8">
        <p className="text-neutral-500">Erro ao carregar tribunais.</p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-2xl font-bold">Tribunais</h1>
      <p className="mt-2 text-sm text-neutral-500">
        {tribunais.length} tribunais disponíveis
      </p>

      <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
        {tribunais.map((t) => (
          <Link
            key={t.codigo}
            href={`/search?tribunal=${t.codigo}`}
            className="flex items-center justify-between rounded-lg border border-neutral-200 p-4 transition hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-800 dark:hover:border-neutral-600 dark:hover:bg-neutral-800/50"
          >
            <div>
              <span className="text-xs font-semibold text-neutral-400">
                {t.codigo}
              </span>
              <p className="text-sm font-medium">{t.nome}</p>
              {t.ultimo_acordao && (
                <p className="mt-0.5 text-xs text-neutral-400">
                  Último: {new Date(t.ultimo_acordao).toLocaleDateString("pt-PT")}
                </p>
              )}
            </div>
            <span className="ml-4 shrink-0 text-lg font-semibold text-neutral-400">
              {t.total_acordaos.toLocaleString("pt-PT")}
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}
