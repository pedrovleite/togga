import Link from "next/link";

export function DescritorBadge({ nome }: { nome: string }) {
  return (
    <Link
      href={`/search?q=${encodeURIComponent(nome)}`}
      className="inline-block rounded-full bg-neutral-100 px-2.5 py-0.5 text-xs font-medium text-neutral-600 transition hover:bg-neutral-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:bg-neutral-800 dark:text-neutral-400 dark:hover:bg-neutral-700 dark:focus-visible:ring-white"
    >
      {nome}
    </Link>
  );
}
