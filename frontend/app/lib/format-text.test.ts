// Run: node --experimental-strip-types app/lib/format-text.test.ts
// (from the frontend/ directory)
import { formatJuridicalText } from "./format-text.ts";

let failed = 0;
function assert(cond: boolean, msg: string) {
  if (!cond) {
    console.error("FAIL:", msg);
    failed++;
  } else {
    console.log("ok:  ", msg);
  }
}

// --- #1: TC-style raw with NO blank lines should still produce multiple paragraphs + headings.
const tcRaw = [
  "ACÓRDÃO",
  "Nº 409/2026",
  "Processo n.º 595/2026",
  "Acordam,",
  "em Plenário, no Tribunal Constitucional,",
  "I. Relatório",
  "1.",
  "Um grupo de cinquenta e",
  "um Deputados à Assembleia da República vem submeter à apreciação deste Tribunal,",
  "em processo de fiscalização preventiva da constitucionalidade,",
  "as normas dos n.ºs 1, 4 e 5 do artigo 69.º-D a aditar ao Código Penal.",
  "2.",
  "As normas objeto do pedido são as constantes dos n.os 1, 4 e 5 do artigo 69.º-D.",
  "II. Fundamentação",
  "Pelo exposto, este Tribunal decide julgar inconstitucional a norma em apreço.",
].join("\n");

const tcHtml = formatJuridicalText(tcRaw);
const tcPCount = (tcHtml.match(/<p /g) || []).length;
const tcH3Count = (tcHtml.match(/<h3 /g) || []).length;
assert(tcPCount >= 4, `TC-style text without blank lines should produce >=4 <p>, got ${tcPCount}`);
assert(tcH3Count >= 2, `TC-style text should produce >=2 <h3>, got ${tcH3Count}`);
assert(/<h3[^>]*>\s*I\. Relatório/.test(tcHtml), "'I. Relatório' should be <h3> in TC text");
assert(/<h3[^>]*>\s*II\. Fundamentação/.test(tcHtml), "'II. Fundamentação' should be <h3> in TC text");

// --- #2: numbered list items with sentence content should NOT become <h3>.
const numberedRaw = [
  "I - Relatório",
  "",
  "1. Os factos",
  "",
  "5. O Réu interpôs recurso de revista, concluindo nas suas alegações que o tribunal errou na apreciação da prova.",
  "",
  "27. BB: arguida ouvida em audiência.",
].join("\n");

const numHtml = formatJuridicalText(numberedRaw);
assert(/<h3[^>]*>\s*I - Relatório/.test(numHtml), "'I - Relatório' should be <h3>");
assert(/<h3[^>]*>\s*1\. Os factos/.test(numHtml), "'1. Os factos' should be <h3>");
assert(
  !/<h3[^>]*>\s*5\. O Réu/.test(numHtml),
  "'5. O Réu interpôs...' (long sentence) should NOT be <h3>",
);
assert(
  !/<h3[^>]*>\s*27\. BB:/.test(numHtml),
  "'27. BB: arguida...' should NOT be <h3>",
);

// --- #3: real-world DGSI shape "I\n-\n Title" (three lines) should produce one heading.
const realRomanRaw = [
  "Cumpre apreciar as questões suscitadas:",
  "",
  "",
  "I ",
  "-",
  " Impugnação da matéria de facto",
  "",
  "",
  "a) valoração de prova proibida",
  "",
  "",
  "II ",
  "-",
  " Questões relacionadas com a medida concreta da pena",
  "",
  "",
  "b) excesso",
].join("\n");
const realRomanHtml = formatJuridicalText(realRomanRaw);
assert(
  /<h3[^>]*>\s*I - Impugnação da matéria de facto/.test(realRomanHtml),
  "'I\\n-\\n Impugnação...' should collapse into one <h3>",
);
assert(
  /<h3[^>]*>\s*II - Questões relacionadas com a medida concreta da pena/.test(realRomanHtml),
  "'II\\n-\\n Questões...' should collapse into one <h3>",
);
assert(
  !/<p[^>]*>\s*I -\s*<\/p>/.test(realRomanHtml),
  "no orphan '<p>I -</p>' should appear",
);
assert(
  !/<p[^>]*>\s*II -\s*<\/p>/.test(realRomanHtml),
  "no orphan '<p>II -</p>' should appear",
);

// --- #4: existing well-formed text still works
const normalRaw = [
  "1. Relatório",
  "",
  "No processo comum...",
  "",
  "2. Fundamentação",
  "",
  "Considerando os factos provados...",
].join("\n");
const normalHtml = formatJuridicalText(normalRaw);
assert(/<h3[^>]*>\s*1\. Relatório/.test(normalHtml), "'1. Relatório' should be <h3>");
assert(/<h3[^>]*>\s*2\. Fundamentação/.test(normalHtml), "'2. Fundamentação' should be <h3>");
const normalPCount = (normalHtml.match(/<p /g) || []).length;
assert(normalPCount >= 2, `Normal text should have >=2 <p>, got ${normalPCount}`);

// --- #5: multi-letter alphabetical list markers (z), aa), bb), cc)…) split into paragraphs.
const multiLetterListRaw = [
  "z)",
  "A quantia de 2.282,67€, ao Hospital da Luz Coimbra, S.A., pela assistência prestada ao sinistrado DD.",
  "aa)",
  "A quantia de 655,00€, ao sinistrado DD, para liquidação de adiantamento.",
  "bb)",
  "A quantia de 12,50€, ao sinistrado DD, para liquidação de adiantamento.",
  "cc)",
  "A quantia de 2.042,60€, ao sinistrado DD, para liquidação de adiantamento.",
  "zz)",
  "A quantia final.",
].join("\n");
const multiLetterHtml = formatJuridicalText(multiLetterListRaw);
const multiLetterPCount = (multiLetterHtml.match(/<p /g) || []).length;
assert(
  multiLetterPCount >= 5,
  `multi-letter list markers should produce >=5 <p>, got ${multiLetterPCount}`,
);
assert(/<p[^>]*>z\) A quantia/.test(multiLetterHtml), "'z) A quantia…' should be its own <p>");
assert(/<p[^>]*>aa\) A quantia/.test(multiLetterHtml), "'aa) A quantia…' should be its own <p>");
assert(/<p[^>]*>bb\) A quantia/.test(multiLetterHtml), "'bb) A quantia…' should be its own <p>");
assert(/<p[^>]*>cc\) A quantia/.test(multiLetterHtml), "'cc) A quantia…' should be its own <p>");
assert(/<p[^>]*>zz\) A quantia final/.test(multiLetterHtml), "'zz) A quantia final.' should be its own <p>");

// --- #6: degree markers (5.ª., 45.º) and single-letter (J.) absorb next line, no orphan <p>
const orphanMarkersRaw = [
  "Texto inicial completo.",
  "",
  "5.ª.",
  "",
  "Continuação relevante do raciocínio.",
  "",
  "45.º",
  "",
  "Outro parágrafo.",
  "",
  "J.",
  "",
  "Comentário final.",
].join("\n");
const orphanMarkersHtml = formatJuridicalText(orphanMarkersRaw);
assert(
  !/<p[^>]*>\s*5\.ª\.\s*<\/p>/.test(orphanMarkersHtml),
  "'5.ª.' should not be a standalone <p>",
);
assert(
  !/<p[^>]*>\s*45\.º\s*<\/p>/.test(orphanMarkersHtml),
  "'45.º' should not be a standalone <p>",
);
assert(
  !/<p[^>]*>\s*J\.\s*<\/p>/.test(orphanMarkersHtml),
  "'J.' should not be a standalone <p>",
);
// And they should reappear glued to next content
assert(
  /5\.ª\.\s+Continuação/.test(orphanMarkersHtml),
  "'5.ª.' should be glued with 'Continuação relevante…'",
);
assert(
  /45\.º\s+Outro/.test(orphanMarkersHtml),
  "'45.º' should be glued with 'Outro parágrafo.'",
);
assert(
  /J\.\s+Comentário/.test(orphanMarkersHtml),
  "'J.' should be glued with 'Comentário final.'",
);

// --- #7: labels "N. NOME:" followed by content glue into a single paragraph
const labelsRaw = [
  "Texto introdutório.",
  "",
  "27. BB:",
  "arguida ouvida em audiência, prestou as declarações relevantes.",
  "",
  "28. CC:",
  "outro arguido também ouvido na mesma sessão.",
].join("\n");
const labelsHtml = formatJuridicalText(labelsRaw);
assert(
  !/<p[^>]*>\s*27\. BB:\s*<\/p>/.test(labelsHtml),
  "'27. BB:' should not be a standalone <p>",
);
assert(
  /27\. BB:\s+arguida/.test(labelsHtml),
  "'27. BB:' should be glued with 'arguida ouvida…'",
);
assert(
  /28\. CC:\s+outro/.test(labelsHtml),
  "'28. CC:' should be glued with 'outro arguido…'",
);

// --- #8: long paragraphs (> 1500 chars) get split at sentence boundaries
{
  const sentence = "Considerando o que se expôs no requerimento da fiscalização preventiva do Decreto da Assembleia da República, verifica-se que o Acórdão acolheu a preocupação ai expressa, ideia comum à doutrina e jurisprudência sobre o tema. "; // ~220 chars
  const mega = (sentence.repeat(8) + "Pelo exposto, decide o Tribunal. " + sentence.repeat(8)).trim();
  // ~3500 chars with sentence boundaries every ~220 chars
  const megaHtml = formatJuridicalText(mega);
  const ps = megaHtml.match(/<p[^>]*>[^<]*<\/p>/g) ?? [];
  assert(ps.length >= 2, `mega paragraph should split into >=2 <p>, got ${ps.length}`);
  const longest = Math.max(...ps.map((p) => (p.match(/>([^<]+)</)?.[1] ?? "").length));
  assert(longest <= 1700, `no <p> should much exceed 1500 chars, longest=${longest}`);
}

// --- #9: content inside «...» does NOT get split mid-quote
{
  const insideQuote = "Texto curto antes. «Início da citação. Frase dentro da citação. Outra frase dentro. Mais uma frase ainda. Conclusão da citação.» Texto depois.";
  // Pad to >1500 chars by repeating to force the "long paragraph" branch
  const padded = insideQuote + " " + "Frase extra fora da citação. ".repeat(60);
  const html = formatJuridicalText(padded);
  // The quoted region should remain intact in whichever paragraph contains it
  assert(/«Início da citação\. Frase dentro da citação\. Outra frase dentro\. Mais uma frase ainda\. Conclusão da citação\.»/.test(html), "quoted region not split mid-quote");
}

// --- #10: short paragraphs are not split
{
  const shortRaw = "Frase um. Frase dois. Frase três.";
  const html = formatJuridicalText(shortRaw);
  const ps = html.match(/<p[^>]*>/g) ?? [];
  assert(ps.length === 1, `short text (3 sentences in 1 paragraph) stays as 1 <p>, got ${ps.length}`);
}

// --- #11: no regression — "Acordam..." opening keeps italic styling
const acordamRaw = "Acordam na 6.ª Secção Cível do Supremo Tribunal de Justiça,\n\nI - Relatório";
const acordamHtml = formatJuridicalText(acordamRaw);
assert(/font-medium italic/.test(acordamHtml), "'Acordam...' opening should keep italic styling");

if (failed > 0) {
  console.error(`\n${failed} test(s) failed`);
  process.exit(1);
}
console.log("\nAll tests passed.");
