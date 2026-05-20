import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { api } from "../../lib/api";
import { absoluteUrl, truncateForMeta } from "../../lib/site-url";
import { tribunalHref } from "../../lib/tribunal-slug";

export const dynamic = "force-dynamic";

interface ProcessoItem {
  id: number;
  tribunal: string;
  source: string;
  processo: string;
  n_documento: string | null;
  data_sessao: string | null;
  relator: string | null;
  seccao: string | null;
  url_original: string;
  texto_snippet: string | null;
  primary: boolean;
}

interface ProcessoListResponse {
  processo: string;
  total: number;
  page: number;
  per_page: number;
  items: ProcessoItem[];
}

function formatDate(iso: string | null): string {
  if (!iso) return "—";
  try {
    const d = new Date(iso);
    return d.toLocaleDateString("pt-PT", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const decoded = decodeURIComponent(id);
  try {
    const data = await api<ProcessoListResponse>(
      `/processos/${encodeURIComponent(decoded)}`,
    );
    const primary = data.items.find((it) => it.primary) ?? data.items[0];
    const desc = truncateForMeta(
      primary
        ? `Processo ${decoded} — ${data.total} acórdão${data.total === 1 ? "" : "s"} (${primary.tribunal})`
        : `Processo ${decoded}`,
    );
    // FR-D5: canonical aponta para o acórdão primary (ou self se N=1)
    const canonical =
      data.total === 1 && primary
        ? absoluteUrl(`/acordao/${primary.id}`)
        : absoluteUrl(`/processo/${encodeURIComponent(decoded)}`);
    return {
      title: `${decoded} — Togga`,
      description: desc,
      alternates: { canonical },
      openGraph: {
        title: `Processo ${decoded}`,
        description: desc,
        type: "website",
        url: canonical,
      },
    };
  } catch {
    return { title: `Processo ${decoded} — Togga` };
  }
}

export default async function ProcessoPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const decoded = decodeURIComponent(id);

  let data: ProcessoListResponse;
  try {
    data = await api<ProcessoListResponse>(
      `/processos/${encodeURIComponent(decoded)}`,
    );
  } catch {
    notFound();
  }

  const items = data.items ?? [];
  if (items.length === 0) notFound();

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      {items.length >= 2 ? (
        <header className="mb-6">
          <h1 className="text-2xl font-semibold">
            Processo {decoded}
          </h1>
          <p className="mt-1 text-neutral-600 dark:text-neutral-400">
            Este processo tem {data.total} acórdãos:
          </p>
        </header>
      ) : (
        <header className="mb-6">
          <h1 className="text-2xl font-semibold">Processo {decoded}</h1>
        </header>
      )}

      <ul className="space-y-3">
        {items.map((it) => (
          <li
            key={it.id}
            className="rounded-lg border border-neutral-200 dark:border-neutral-800 p-4 hover:border-neutral-400 dark:hover:border-neutral-600 transition"
          >
            <div className="flex items-baseline justify-between gap-3">
              <h2 className="text-lg font-medium">
                {it.n_documento
                  ? `Acórdão ${it.n_documento}`
                  : `Acórdão ${it.id}`}
                {it.primary && items.length >= 2 && (
                  <span className="ml-2 inline-block text-xs rounded bg-blue-100 text-blue-700 px-2 py-0.5 dark:bg-blue-900/30 dark:text-blue-300">
                    principal
                  </span>
                )}
              </h2>
              <span className="text-sm text-neutral-500 whitespace-nowrap">
                {formatDate(it.data_sessao)}
              </span>
            </div>
            <p className="mt-1 text-sm text-neutral-600 dark:text-neutral-400">
              <Link href={tribunalHref(it.tribunal)} className="underline">
                {it.tribunal}
              </Link>
              {it.seccao && ` · ${it.seccao}`}
              {it.relator && ` · ${it.relator}`}
            </p>
            {it.texto_snippet && (
              <p className="mt-3 text-sm text-neutral-700 dark:text-neutral-300">
                {it.texto_snippet}…
              </p>
            )}
            <div className="mt-3 flex justify-end">
              <Link
                href={`/acordao/${it.id}`}
                className="text-sm font-medium text-blue-600 hover:text-blue-700 dark:text-blue-400"
              >
                Ver mais →
              </Link>
            </div>
          </li>
        ))}
      </ul>

      {data.total > data.per_page && (
        <div className="mt-6 text-center">
          <p className="text-sm text-neutral-500">
            A mostrar {items.length} de {data.total}.
            {data.page * data.per_page < data.total && (
              <>
                {" "}
                <Link
                  href={`/processo/${encodeURIComponent(decoded)}?page=${data.page + 1}`}
                  className="underline text-blue-600 dark:text-blue-400"
                >
                  Página seguinte →
                </Link>
              </>
            )}
          </p>
        </div>
      )}
    </main>
  );
}
