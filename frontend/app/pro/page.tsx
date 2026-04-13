import Link from "next/link";

export default function ProPage() {
  return (
    <div className="flex flex-1 items-center justify-center px-4 py-16">
      <div className="w-full max-w-lg text-center">
        <h1 className="text-3xl font-bold">Togga Pro</h1>
        <p className="mt-2 text-neutral-600 dark:text-neutral-400">
          Pesquisa avançada de jurisprudência sem limites
        </p>

        <div className="mt-8 rounded-xl border border-neutral-200 p-6 text-left dark:border-neutral-800">
          <div className="flex items-baseline justify-between">
            <h2 className="text-lg font-semibold">Plano Pro</h2>
            <p className="text-2xl font-bold">
              9,99
              <span className="text-sm font-normal text-neutral-500">
                /mês
              </span>
            </p>
          </div>

          <ul className="mt-6 space-y-3 text-sm">
            <li className="flex items-start gap-2">
              <span className="mt-0.5 text-neutral-400">-</span>
              Pesquisas ilimitadas
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-0.5 text-neutral-400">-</span>
              Acesso a texto integral
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-0.5 text-neutral-400">-</span>
              Alertas de jurisprudência
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-0.5 text-neutral-400">-</span>
              Exportação de resultados
            </li>
            <li className="flex items-start gap-2">
              <span className="mt-0.5 text-neutral-400">-</span>
              Suporte prioritário
            </li>
          </ul>

          <Link
            href="/auth/register"
            className="mt-6 block w-full rounded-lg bg-neutral-900 py-2.5 text-center text-sm font-medium text-white transition hover:bg-neutral-700 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
          >
            Começar agora
          </Link>
        </div>

        <p className="mt-6 text-xs text-neutral-400">
          Plano gratuito: 10 pesquisas por dia. Sem necessidade de cartão de
          crédito.
        </p>
      </div>
    </div>
  );
}
