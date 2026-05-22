import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Política de Cookies — Togga",
  description: "Que cookies usamos. Apenas estritamente necessários, sem tracking.",
};

export default function CookiesPage() {
  return (
    <article className="mx-auto max-w-3xl px-4 py-10 text-neutral-800 dark:text-neutral-200">
      <h1 className="text-3xl font-bold">Política de Cookies</h1>
      <p className="mt-2 text-sm text-neutral-500">Última atualização: 22 de maio de 2026</p>

      <h2 className="mt-8 text-xl font-semibold">1. O que são cookies</h2>
      <p className="mt-2">
        Cookies são pequenos ficheiros de texto armazenados no navegador
        do utilizador quando este visita um website. Permitem reconhecer o
        utilizador entre páginas e manter sessão iniciada.
      </p>

      <h2 className="mt-8 text-xl font-semibold">2. Cookies que usamos</h2>
      <p className="mt-2">
        O Togga usa <strong>apenas cookies estritamente necessários</strong>{" "}
        ao funcionamento do serviço. Estes cookies estão isentos de
        consentimento prévio nos termos do art. 5.º, n.º 3, segunda parte
        da Diretiva 2002/58/CE (ePrivacy) e do art. 5.º da Lei n.º 41/2004,
        de 18 de agosto.
      </p>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full min-w-[520px] border-collapse text-sm">
          <thead>
            <tr className="border-b border-neutral-200 dark:border-neutral-800">
              <th className="py-2 pr-3 text-left">Nome</th>
              <th className="py-2 pr-3 text-left">Finalidade</th>
              <th className="py-2 pr-3 text-left">Duração</th>
              <th className="py-2 text-left">Tipo</th>
            </tr>
          </thead>
          <tbody>
            <tr className="border-b border-neutral-100 dark:border-neutral-900">
              <td className="py-2 pr-3"><code>session_token</code></td>
              <td className="py-2 pr-3">Autenticação — mantém a sessão iniciada após login</td>
              <td className="py-2 pr-3 whitespace-nowrap">30 dias</td>
              <td className="py-2">Essencial</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 className="mt-8 text-xl font-semibold">3. LocalStorage (não é cookie)</h2>
      <p className="mt-2">
        O Togga utiliza o LocalStorage do navegador apenas para guardar a
        sua preferência de tema (claro/escuro). LocalStorage não é
        considerado cookie pela ePrivacy e não envolve transmissão para o
        servidor.
      </p>

      <h2 className="mt-8 text-xl font-semibold">4. Cookies de terceiros / tracking</h2>
      <p className="mt-2">
        O Togga <strong>não utiliza</strong> cookies de terceiros nem
        ferramentas de tracking (Google Analytics, Google Tag Manager,
        Facebook Pixel, etc.). Não fazemos profiling cross-site.
      </p>
      <p className="mt-2">
        Pela mesma razão, <strong>não apresentamos cookie consent banner</strong>:
        sem cookies não essenciais, não há consentimento a recolher.
      </p>

      <h2 className="mt-8 text-xl font-semibold">5. Como gerir cookies no seu navegador</h2>
      <p className="mt-2">
        Pode bloquear ou eliminar cookies a qualquer momento nas definições
        do seu navegador. Atenção: bloquear o cookie de sessão impede o
        login no Togga.
      </p>
      <ul className="mt-2 list-disc pl-6 space-y-1">
        <li>
          <a
            className="underline"
            target="_blank"
            rel="noopener noreferrer"
            href="https://support.google.com/chrome/answer/95647"
          >
            Chrome
          </a>
        </li>
        <li>
          <a
            className="underline"
            target="_blank"
            rel="noopener noreferrer"
            href="https://support.mozilla.org/pt-PT/kb/ative-e-desative-os-cookies-que-os-sites-utilizam-"
          >
            Firefox
          </a>
        </li>
        <li>
          <a
            className="underline"
            target="_blank"
            rel="noopener noreferrer"
            href="https://support.apple.com/pt-pt/guide/safari/sfri11471/mac"
          >
            Safari
          </a>
        </li>
        <li>
          <a
            className="underline"
            target="_blank"
            rel="noopener noreferrer"
            href="https://support.microsoft.com/pt-pt/microsoft-edge/eliminar-cookies-no-microsoft-edge-63947406-40ac-c3b8-57b9-2a946a29ae09"
          >
            Edge
          </a>
        </li>
      </ul>

      <h2 className="mt-8 text-xl font-semibold">6. Alterações a esta política</h2>
      <p className="mt-2">
        Se passarmos a usar cookies não essenciais (e.g. analytics),
        apresentaremos um banner de consentimento e actualizaremos esta
        página.
      </p>

      <h2 className="mt-8 text-xl font-semibold">7. Contactos</h2>
      <p className="mt-2">
        <a className="underline" href="mailto:togga.law@gmail.com">togga.law@gmail.com</a>
      </p>
    </article>
  );
}
