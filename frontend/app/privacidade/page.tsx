import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Política de Privacidade — Togga",
  description: "Como tratamos os seus dados pessoais. Conformidade com RGPD e Lei 58/2019.",
};

export default function PrivacidadePage() {
  return (
    <article className="mx-auto max-w-3xl px-4 py-10 text-neutral-800 dark:text-neutral-200">
      <h1 className="text-3xl font-bold">Política de Privacidade</h1>
      <p className="mt-2 text-sm text-neutral-500">Última atualização: 22 de maio de 2026</p>

      <p className="mt-6">
        Esta política descreve como a Togga recolhe, utiliza e protege os
        dados pessoais dos seus utilizadores, em conformidade com o
        Regulamento Geral sobre a Proteção de Dados (RGPD — Regulamento UE
        2016/679), a Lei n.º 58/2019, de 8 de agosto, e demais
        legislação aplicável.
      </p>

      <h2 className="mt-8 text-xl font-semibold">1. Quem somos</h2>
      <p className="mt-2">
        <strong>Responsável pelo tratamento:</strong> Togga<br />
        <strong>NIF:</strong> [TODO — preencher]<br />
        <strong>Sede:</strong> [TODO — preencher]<br />
        <strong>Email:</strong>{" "}
        <a className="underline" href="mailto:togga.law@gmail.com">
          togga.law@gmail.com
        </a>
      </p>

      <h2 className="mt-8 text-xl font-semibold">2. Que dados recolhemos</h2>
      <ul className="mt-2 list-disc pl-6 space-y-1">
        <li>
          <strong>Dados de conta:</strong> email, nome, password (encriptada em hash), data de criação
        </li>
        <li>
          <strong>Dados de utilização:</strong> histórico de pesquisas (Pro), anotações, coleções, alertas configurados
        </li>
        <li>
          <strong>Dados de pagamento:</strong> processados pela Stripe (não armazenamos números de cartão); guardamos apenas o ID de cliente Stripe e estado de subscrição
        </li>
        <li>
          <strong>Dados técnicos:</strong> endereço IP (em logs de servidor, retidos 30 dias), data e hora de acessos, identificador de sessão
        </li>
        <li>
          <strong>Comunicações:</strong> emails que nos envia
        </li>
      </ul>

      <h2 className="mt-8 text-xl font-semibold">3. Para que finalidades e com que base legal</h2>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full min-w-[520px] border-collapse text-sm">
          <thead>
            <tr className="border-b border-neutral-200 dark:border-neutral-800">
              <th className="py-2 pr-3 text-left">Finalidade</th>
              <th className="py-2 text-left">Base legal (RGPD art. 6)</th>
            </tr>
          </thead>
          <tbody>
            <tr className="border-b border-neutral-100 dark:border-neutral-900">
              <td className="py-2 pr-3">Prestação do serviço (conta, pesquisa, leitura)</td>
              <td className="py-2">Execução de contrato (al. b)</td>
            </tr>
            <tr className="border-b border-neutral-100 dark:border-neutral-900">
              <td className="py-2 pr-3">Faturação e gestão de subscrições Pro</td>
              <td className="py-2">Execução de contrato + Obrigação legal (al. b, c)</td>
            </tr>
            <tr className="border-b border-neutral-100 dark:border-neutral-900">
              <td className="py-2 pr-3">Envio de emails transacionais (registo, password reset, alertas)</td>
              <td className="py-2">Execução de contrato (al. b)</td>
            </tr>
            <tr className="border-b border-neutral-100 dark:border-neutral-900">
              <td className="py-2 pr-3">Segurança, prevenção de fraude e logs</td>
              <td className="py-2">Interesse legítimo (al. f)</td>
            </tr>
            <tr>
              <td className="py-2 pr-3">Cumprimento de obrigações legais (e.g. fiscais)</td>
              <td className="py-2">Obrigação legal (al. c)</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 className="mt-8 text-xl font-semibold">4. Com quem partilhamos os dados</h2>
      <p className="mt-2">
        Recorremos a subcontratantes (data processors) com garantias contratuais de RGPD compliance:
      </p>
      <ul className="mt-2 list-disc pl-6 space-y-1">
        <li>
          <strong>Hetzner Online GmbH</strong> (Alemanha) — hospedagem do servidor.
          UE; sem transferência internacional.
        </li>
        <li>
          <strong>Stripe Payments Europe Ltd</strong> (Irlanda) — processamento de pagamentos.
          UE; sem transferência internacional.
        </li>
        <li>
          <strong>Resend, Inc.</strong> (EUA) — envio de emails transacionais.
          Transferência sujeita a Standard Contractual Clauses (SCC) aprovadas pela Comissão Europeia.
        </li>
      </ul>
      <p className="mt-2">
        Não vendemos nem partilhamos dados pessoais para fins de marketing
        de terceiros.
      </p>

      <h2 className="mt-8 text-xl font-semibold">5. Transferências internacionais</h2>
      <p className="mt-2">
        A única transferência fora do Espaço Económico Europeu (EEE) ocorre
        com o sub-processor Resend (EUA), exclusivamente para envio de
        emails transacionais. Esta transferência está coberta pelas
        Standard Contractual Clauses (SCC) aprovadas pela Comissão Europeia
        ao abrigo do RGPD art. 46.
      </p>

      <h2 className="mt-8 text-xl font-semibold">6. Quanto tempo conservamos</h2>
      <ul className="mt-2 list-disc pl-6 space-y-1">
        <li>Conta de utilizador: enquanto a conta estiver activa + 90 dias após eliminação</li>
        <li>Histórico de faturação: 10 anos (obrigação legal fiscal)</li>
        <li>Histórico de pesquisas Pro: enquanto a conta estiver activa</li>
        <li>Logs técnicos (IPs): 30 dias</li>
        <li>Tokens de verificação/recuperação password: 24 horas / 1 hora respectivamente</li>
      </ul>

      <h2 className="mt-8 text-xl font-semibold">7. Os seus direitos</h2>
      <p className="mt-2">
        Enquanto titular dos dados, tem os seguintes direitos (RGPD arts. 15-22):
      </p>
      <ul className="mt-2 list-disc pl-6 space-y-1">
        <li><strong>Acesso</strong> — saber que dados temos sobre si</li>
        <li><strong>Rectificação</strong> — corrigir dados incorrectos</li>
        <li><strong>Apagamento</strong> (&ldquo;direito ao esquecimento&rdquo;)</li>
        <li><strong>Limitação</strong> do tratamento</li>
        <li><strong>Oposição</strong> ao tratamento baseado em interesse legítimo</li>
        <li><strong>Portabilidade</strong> dos dados em formato estruturado</li>
        <li><strong>Retirada do consentimento</strong>, sempre que aplicável</li>
        <li><strong>Não ser sujeito a decisões automatizadas</strong> que produzam efeitos jurídicos (não usamos esse tipo de decisão)</li>
      </ul>

      <h2 className="mt-8 text-xl font-semibold">8. Como exercer os direitos</h2>
      <p className="mt-2">
        Envie um email para{" "}
        <a className="underline" href="mailto:togga.law@gmail.com">
          togga.law@gmail.com
        </a>{" "}
        identificando o pedido. Responderemos no prazo máximo de <strong>30 dias</strong> (RGPD art. 12).
      </p>

      <h2 className="mt-8 text-xl font-semibold">9. Direito de reclamação à autoridade de controlo</h2>
      <p className="mt-2">
        Tem o direito de apresentar reclamação à Comissão Nacional de Protecção
        de Dados (CNPD):
      </p>
      <p className="mt-2">
        <strong>CNPD</strong> — Av. D. Carlos I, 134 — 1.º, 1200-651 Lisboa<br />
        Tel: +351 213 928 400 · Email: geral@cnpd.pt · Web:{" "}
        <a className="underline" href="https://www.cnpd.pt" target="_blank" rel="noopener noreferrer">
          www.cnpd.pt
        </a>
      </p>

      <h2 className="mt-8 text-xl font-semibold">10. Decisões automatizadas e profiling</h2>
      <p className="mt-2">
        Não tomamos decisões baseadas exclusivamente em tratamento
        automatizado que produzam efeitos legais ou afectem
        significativamente os utilizadores.
      </p>

      <h2 className="mt-8 text-xl font-semibold">11. Segurança</h2>
      <p className="mt-2">
        Implementamos medidas técnicas e organizativas adequadas para
        proteger os dados pessoais: encriptação em trânsito (HTTPS/TLS),
        passwords armazenadas com hash (bcrypt), sessões com cookies
        HttpOnly+Secure+SameSite, controlo de acesso, backups e logging.
      </p>

      <h2 className="mt-8 text-xl font-semibold">12. Alterações a esta política</h2>
      <p className="mt-2">
        Podemos alterar esta política para reflectir mudanças no serviço ou
        na legislação aplicável. Alterações substantivas serão comunicadas
        por email aos utilizadores registados.
      </p>

      <h2 className="mt-8 text-xl font-semibold">13. Contactos</h2>
      <p className="mt-2">
        Qualquer questão sobre esta política:{" "}
        <a className="underline" href="mailto:togga.law@gmail.com">
          togga.law@gmail.com
        </a>
      </p>
    </article>
  );
}
