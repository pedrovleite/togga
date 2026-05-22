import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Termos e Condições — Togga",
  description: "Termos de utilização do serviço Togga. Lei portuguesa aplicável.",
};

export default function TermosPage() {
  return (
    <article className="mx-auto max-w-3xl px-4 py-10 text-neutral-800 dark:text-neutral-200">
      <h1 className="text-3xl font-bold">Termos e Condições</h1>
      <p className="mt-2 text-sm text-neutral-500">Última atualização: 22 de maio de 2026</p>

      <p className="mt-6">
        Estes Termos e Condições regulam a utilização do serviço Togga.
        Ao registar-se ou utilizar o Togga, o utilizador aceita
        expressamente o conteúdo destes termos.
      </p>

      <h2 className="mt-8 text-xl font-semibold">1. Identificação do prestador</h2>
      <p className="mt-2">
        <strong>Togga</strong><br />
        <strong>NIF:</strong> [TODO — preencher]<br />
        <strong>Sede:</strong> [TODO — preencher]<br />
        <strong>Email:</strong>{" "}
        <a className="underline" href="mailto:togga.law@gmail.com">togga.law@gmail.com</a>
      </p>

      <h2 className="mt-8 text-xl font-semibold">2. Aceitação dos termos</h2>
      <p className="mt-2">
        A criação de uma conta no Togga implica a aceitação integral destes
        termos e da{" "}
        <a className="underline" href="/privacidade">Política de Privacidade</a>.
        Quem não concordar com algum dos pontos não deve usar o serviço.
      </p>

      <h2 className="mt-8 text-xl font-semibold">3. Descrição do serviço</h2>
      <p className="mt-2">
        O Togga é uma plataforma web de pesquisa e leitura de jurisprudência
        portuguesa. Os acórdãos disponibilizados são informação pública,
        obtida da DGSI e do Tribunal Constitucional, ao abrigo do princípio
        da publicidade das decisões judiciais (art. 206.º da Constituição da
        República Portuguesa).
      </p>

      <h2 className="mt-8 text-xl font-semibold">4. Registo e conta</h2>
      <p className="mt-2">
        O registo é gratuito e implica a indicação de um email válido. O
        utilizador é responsável pela veracidade dos dados fornecidos e
        pela segurança das suas credenciais (password). O Togga não tem
        acesso a passwords em texto-plano — são armazenadas em hash.
      </p>
      <p className="mt-2">
        O utilizador compromete-se a não criar contas com identidades
        falsas, não partilhar credenciais com terceiros, e a comunicar
        imediatamente qualquer suspeita de uso indevido da sua conta.
      </p>

      <h2 className="mt-8 text-xl font-semibold">5. Conta gratuita (Free)</h2>
      <p className="mt-2">
        A conta gratuita permite pesquisar e ler acórdãos, com limites de
        utilização (e.g. número de pesquisas diárias) descritos na
        plataforma. O Togga reserva-se o direito de alterar estes limites
        com pré-aviso.
      </p>

      <h2 className="mt-8 text-xl font-semibold">6. Subscrição Pro</h2>
      <p className="mt-2">
        Quando disponível, a subscrição Pro desbloqueia funcionalidades
        adicionais (alertas por email, pesquisas ilimitadas, anotações,
        coleções, exportação). O preço e periodicidade são apresentados na
        página{" "}
        <a className="underline" href="/pro">Pro</a> antes da confirmação.
      </p>

      <h2 className="mt-8 text-xl font-semibold">7. Pagamentos</h2>
      <p className="mt-2">
        Os pagamentos são processados pela Stripe Payments Europe Ltd
        (Irlanda). O Togga não armazena dados de cartão. As facturas são
        emitidas em conformidade com a legislação fiscal portuguesa e
        comunicadas por email.
      </p>

      <h2 className="mt-8 text-xl font-semibold">8. Direito de livre resolução</h2>
      <p className="mt-2">
        Nos termos do Decreto-Lei n.º 24/2014, de 14 de fevereiro, o
        utilizador tem o direito de resolver livremente o contrato no prazo
        de <strong>14 dias seguidos</strong> a contar da data da subscrição,
        sem necessidade de justificação.
      </p>
      <p className="mt-2">
        Para exercer o direito, envie um email para{" "}
        <a className="underline" href="mailto:togga.law@gmail.com">togga.law@gmail.com</a>{" "}
        com a indicação inequívoca de resolução. Pode usar o modelo da
        parte B do anexo do referido Decreto-Lei.
      </p>
      <p className="mt-2">
        Se o utilizador solicitar expressamente o início da prestação do
        serviço durante o prazo de 14 dias e exercer depois o direito de
        livre resolução, será devido um montante proporcional ao período
        de utilização efectiva.
      </p>

      <h2 className="mt-8 text-xl font-semibold">9. Cancelamento e renovação</h2>
      <p className="mt-2">
        Subscrições Pro renovam-se automaticamente no fim de cada período
        de facturação, salvo cancelamento prévio pelo utilizador.
      </p>
      <p className="mt-2">
        O cancelamento pode ser feito a qualquer momento através da página
        da conta ou da Stripe Customer Portal. O acesso Pro mantém-se até
        ao fim do período já pago — não há reembolsos proporcionais salvo o
        previsto na cláusula 8.
      </p>

      <h2 className="mt-8 text-xl font-semibold">10. Suspensão e cessação</h2>
      <p className="mt-2">
        O Togga pode suspender ou cessar contas que:
      </p>
      <ul className="mt-2 list-disc pl-6 space-y-1">
        <li>violem estes termos</li>
        <li>tentem extracção massiva ou automatizada não autorizada (scraping)</li>
        <li>realizem ataques ou tentativas de violação de segurança</li>
        <li>impeçam o normal funcionamento do serviço</li>
      </ul>
      <p className="mt-2">
        O utilizador pode encerrar a sua conta a qualquer momento
        comunicando por email.
      </p>

      <h2 className="mt-8 text-xl font-semibold">11. Propriedade intelectual</h2>
      <p className="mt-2">
        Os acórdãos são informação pública e não estão protegidos por
        direitos de autor (art. 7.º, n.º 1, al. a) do CDADC).
      </p>
      <p className="mt-2">
        O Togga detém direitos sobre a plataforma, interface, lógica de
        agregação, indexação de pesquisa, anotações editoriais e demais
        elementos próprios da plataforma. O conteúdo da plataforma destina-se a
        uso pessoal e profissional individual; utilização em larga escala,
        republicação comercial ou treino de modelos de IA carece de autorização
        prévia.
      </p>

      <h2 className="mt-8 text-xl font-semibold">12. Limitação de responsabilidade</h2>
      <p className="mt-2">
        O Togga esforça-se por fornecer informação correcta e actualizada,
        mas <strong>a fonte autoritativa é sempre o tribunal ou o publicador
        original</strong> (DGSI, TC). O utilizador deve verificar os
        acórdãos nas fontes originais antes de uso jurídico crítico.
      </p>
      <p className="mt-2">
        Na máxima extensão permitida por lei, o Togga não será responsável
        por:
      </p>
      <ul className="mt-2 list-disc pl-6 space-y-1">
        <li>erros, omissões ou desactualização dos dados nas fontes originais</li>
        <li>interrupções de serviço por causas alheias (e.g. indisponibilidade da DGSI)</li>
        <li>decisões tomadas com base nos acórdãos apresentados</li>
      </ul>
      <p className="mt-2">
        A responsabilidade contratual máxima do Togga limita-se ao valor pago
        nos últimos 12 meses pelo utilizador a título de subscrição.
      </p>

      <h2 className="mt-8 text-xl font-semibold">13. Privacidade</h2>
      <p className="mt-2">
        O tratamento de dados pessoais é regido pela{" "}
        <a className="underline" href="/privacidade">Política de Privacidade</a>,
        que faz parte integrante destes termos.
      </p>

      <h2 className="mt-8 text-xl font-semibold">14. Alterações aos termos</h2>
      <p className="mt-2">
        O Togga pode alterar estes termos a qualquer momento para reflectir
        mudanças no serviço ou na legislação. Alterações substantivas serão
        comunicadas por email com 30 dias de antecedência. O uso continuado
        após a entrada em vigor implica aceitação tácita.
      </p>

      <h2 className="mt-8 text-xl font-semibold">15. Lei aplicável e jurisdição</h2>
      <p className="mt-2">
        Estes termos regem-se pela lei portuguesa. Para a resolução de
        litígios é competente o foro da comarca de Lisboa, com renúncia
        expressa a qualquer outro.
      </p>
      <p className="mt-2">
        Em alternativa, o utilizador consumidor pode recorrer a um centro
        de arbitragem de conflitos de consumo, ou à plataforma europeia de
        resolução de litígios online em{" "}
        <a
          className="underline"
          href="https://ec.europa.eu/consumers/odr"
          target="_blank"
          rel="noopener noreferrer"
        >
          ec.europa.eu/consumers/odr
        </a>.
      </p>

      <h2 className="mt-8 text-xl font-semibold">16. Contactos</h2>
      <p className="mt-2">
        <a className="underline" href="mailto:togga.law@gmail.com">togga.law@gmail.com</a>
      </p>
    </article>
  );
}
