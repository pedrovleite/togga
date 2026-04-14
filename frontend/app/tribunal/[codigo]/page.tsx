import Link from "next/link";
import { notFound } from "next/navigation";
import { api, type TribunalDetail } from "../../lib/api";
import { SearchBar } from "../../components/search-bar";
import { DescritorBadge } from "../../components/descritor-badge";

export const dynamic = "force-dynamic";

export default async function TribunalPage({
  params,
}: {
  params: Promise<{ codigo: string }>;
}) {
  const { codigo } = await params;

  let tribunal: TribunalDetail;
  try {
    tribunal = await api<TribunalDetail>(`/tribunais/${codigo}`);
  } catch {
    notFound();
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs font-semibold text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400">
        {tribunal.codigo}
      </span>
      <h1 className="mt-2 text-2xl font-bold">{tribunal.nome}</h1>
      <p className="mt-1 text-sm text-neutral-500">
        {tribunal.total_acordaos.toLocaleString("pt-PT")} acórdãos
      </p>

      {/* Pesquisa pre-filtrada */}
      <div className="mt-6">
        <SearchBar defaultValue="" autoFocus={false} />
        <p className="mt-1 text-xs text-neutral-400">
          Pesquisar dentro de {tribunal.codigo}
        </p>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2">
        {/* Top Relatores */}
        {tribunal.top_relatores.length > 0 && (
          <section>
            <h2 className="text-sm font-semibold text-neutral-500">
              Relatores mais frequentes
            </h2>
            <ul className="mt-3 space-y-1.5">
              {tribunal.top_relatores.slice(0, 15).map((r) => (
                <li
                  key={r.nome}
                  className="flex items-center justify-between text-sm"
                >
                  <Link
                    href={`/search?q=${encodeURIComponent(r.nome)}&tribunal=${tribunal.codigo}`}
                    className="text-neutral-700 hover:text-foreground dark:text-neutral-300"
                  >
                    {r.nome}
                  </Link>
                  <span className="text-xs text-neutral-400">{r.total}</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* Top Descritores */}
        {tribunal.top_descritores.length > 0 && (
          <section>
            <h2 className="text-sm font-semibold text-neutral-500">
              Descritores mais frequentes
            </h2>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {tribunal.top_descritores.slice(0, 20).map((d) => (
                <DescritorBadge key={d.nome} nome={d.nome} />
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
