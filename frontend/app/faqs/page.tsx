"use client";

import { useState } from "react";

interface FAQ {
  pergunta: string;
  resposta: string;
}

const SECOES: { titulo: string; faqs: FAQ[] }[] = [
  {
    titulo: "Pesquisa",
    faqs: [
      {
        pergunta: "Como pesquisar acórdãos?",
        resposta:
          "Escreva os termos na barra de pesquisa e clique em Pesquisar. Só aparecem acórdãos que contenham todas as palavras pesquisadas — se pesquisar \"contrato arrendamento denúncia\", cada resultado contém as três.",
      },
      {
        pergunta: "Como pesquisar uma expressão exacta?",
        resposta:
          "Coloque a expressão entre aspas, por exemplo \"exceção de não cumprimento\". Só aparecem acórdãos onde essas palavras surgem exactamente nessa ordem, assinalados com a etiqueta \"frase exacta\".",
      },
      {
        pergunta: "Como são ordenados os resultados?",
        resposta:
          "Por data da sessão: os mais recentes aparecem primeiro. Use o botão \"Mais antigos\" para inverter a ordem — útil para encontrar jurisprudência fundadora sobre um tema.",
      },
      {
        pergunta: "Como filtrar por tribunal?",
        resposta:
          "Há duas formas: antes de pesquisar, selecione os tribunais nas pills abaixo da barra de pesquisa. Depois de pesquisar, pode clicar num tribunal na barra lateral esquerda para filtrar os resultados.",
      },
      {
        pergunta: "O que são os descritores?",
        resposta:
          "Descritores são palavras-chave atribuídas a cada acórdão que identificam os temas jurídicos abordados. Pode clicar num descritor para pesquisar outros acórdãos com o mesmo tema.",
      },
    ],
  },
  {
    titulo: "Acórdãos",
    faqs: [
      {
        pergunta: "Que informação está disponível em cada acórdão?",
        resposta:
          "Cada acórdão inclui: processo, tribunal, data da sessão, relator, sumário, texto integral, descritores, votação, meio processual, decisão e legislação citada.",
      },
      {
        pergunta: "Posso descarregar um acórdão?",
        resposta:
          "Sim. Na página de cada acórdão encontra um botão de download que permite guardar em PDF ou DOCX.",
      },
      {
        pergunta: "Como citar um acórdão?",
        resposta:
          "Na página do acórdão, clique no botão de citação. Pode copiar a referência nos formatos NP 405 ou APA, prontos a colar no seu trabalho.",
      },
      {
        pergunta: "O que são as citações cruzadas?",
        resposta:
          "As citações cruzadas mostram outros acórdãos referenciados no texto integral do acórdão que está a consultar. Permite navegar entre decisões relacionadas.",
      },
    ],
  },
  {
    titulo: "Tribunais",
    faqs: [
      {
        pergunta: "Que tribunais estão disponíveis?",
        resposta:
          "Estão disponíveis 11 tribunais: STJ, STA, Tribunal Constitucional, Tribunal de Contas, Relações de Lisboa, Porto, Coimbra, Guimarães e Évora, e Tribunais Centrais Administrativos Sul e Norte.",
      },
      {
        pergunta: "De onde vêm os dados?",
        resposta:
          "Todos os acórdãos são recolhidos da base de dados oficial do DGSI (dgsi.pt), a base de dados de jurisprudência do Ministério da Justiça.",
      },
      {
        pergunta: "Com que frequência são atualizados?",
        resposta:
          "A base de dados é atualizada diariamente com os novos acórdãos publicados no DGSI.",
      },
    ],
  },
  {
    titulo: "Coleções e Anotações",
    faqs: [
      {
        pergunta: "O que são as coleções?",
        resposta:
          "As coleções permitem organizar acórdãos em pastas temáticas. Por exemplo, pode criar uma coleção \"Direito do Trabalho\" e guardar lá os acórdãos relevantes para o seu caso.",
      },
      {
        pergunta: "Posso fazer anotações nos acórdãos?",
        resposta:
          "Sim. Na página de cada acórdão pode adicionar notas privadas com cores diferentes. As notas são visíveis apenas para si.",
      },
      {
        pergunta: "Preciso de conta Pro para usar coleções?",
        resposta:
          "Sim. As coleções, anotações e downloads são funcionalidades do plano Pro.",
      },
    ],
  },
  {
    titulo: "Conta e Plano Pro",
    faqs: [
      {
        pergunta: "Quantas pesquisas posso fazer gratuitamente?",
        resposta:
          "O plano gratuito permite 3 pesquisas por dia; contas com email por verificar têm 1 pesquisa por dia até confirmarem o email. O limite renova à meia-noite.",
      },
      {
        pergunta: "O que inclui o plano Pro?",
        resposta:
          "Pesquisas ilimitadas, download em PDF e DOCX, coleções, anotações privadas e acesso a todos os filtros avançados. Preços a anunciar.",
      },
      {
        pergunta: "Como cancelo a subscrição?",
        resposta:
          "Pode cancelar a qualquer momento na página da sua conta. A subscrição mantém-se ativa até ao final do período pago.",
      },
    ],
  },
];

function FAQItem({ faq }: { faq: FAQ }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="border-b border-neutral-100 dark:border-neutral-800">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between py-4 text-left text-sm font-medium transition hover:text-neutral-900 dark:hover:text-white"
      >
        {faq.pergunta}
        <span className="ml-4 shrink-0 text-neutral-400">
          {open ? "\u2212" : "+"}
        </span>
      </button>
      {open && (
        <p className="pb-4 text-sm leading-relaxed text-neutral-600 dark:text-neutral-400">
          {faq.resposta}
        </p>
      )}
    </div>
  );
}

export default function FAQsPage() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <h1 className="text-2xl font-bold">Perguntas Frequentes</h1>
      <p className="mt-2 text-sm text-neutral-500">
        Tudo o que precisa de saber para usar o Togga.
      </p>

      <div className="mt-8 space-y-8">
        {SECOES.map((secao) => (
          <section key={secao.titulo}>
            <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-400">
              {secao.titulo}
            </h2>
            <div className="mt-3">
              {secao.faqs.map((faq) => (
                <FAQItem key={faq.pergunta} faq={faq} />
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
