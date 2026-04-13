"use client";

import { useCallback } from "react";
import type { AcordaoDetail } from "../lib/api";

export function DownloadDocx({ acordao }: { acordao: AcordaoDetail }) {
  const generate = useCallback(async () => {
    const {
      Document,
      Paragraph,
      TextRun,
      HeadingLevel,
      AlignmentType,
      Packer,
      TabStopType,
      TabStopPosition,
    } = await import("docx");
    const { saveAs } = await import("file-saver");

    const date = acordao.data_sessao
      ? new Date(acordao.data_sessao).toLocaleDateString("pt-PT", {
          year: "numeric",
          month: "long",
          day: "numeric",
        })
      : "";

    const children: InstanceType<typeof Paragraph>[] = [];

    // Header
    children.push(
      new Paragraph({
        heading: HeadingLevel.HEADING_1,
        children: [new TextRun({ text: `Processo ${acordao.processo}`, bold: true })],
      }),
    );
    children.push(
      new Paragraph({
        children: [new TextRun({ text: acordao.tribunal_nome, italics: true, size: 22 })],
      }),
    );
    children.push(new Paragraph({ children: [] }));

    // Metadados
    const meta: [string, string][] = [];
    if (acordao.relator) meta.push(["Relator", acordao.relator]);
    if (date) meta.push(["Data da Sessão", date]);
    if (acordao.votacao) meta.push(["Votação", acordao.votacao]);
    if (acordao.meio_processual) meta.push(["Meio Processual", acordao.meio_processual]);
    if (acordao.decisao_resumo) meta.push(["Decisão", acordao.decisao_resumo]);
    if (acordao.area_tematica) meta.push(["Área Temática", acordao.area_tematica]);

    for (const [label, value] of meta) {
      children.push(
        new Paragraph({
          children: [
            new TextRun({ text: `${label}: `, bold: true, size: 20 }),
            new TextRun({ text: value, size: 20 }),
          ],
        }),
      );
    }

    // Descritores
    if (acordao.descritores.length > 0) {
      children.push(new Paragraph({ children: [] }));
      children.push(
        new Paragraph({
          children: [
            new TextRun({
              text: acordao.descritores.join(" · "),
              italics: true,
              size: 18,
              color: "666666",
            }),
          ],
        }),
      );
    }

    // Sumário
    if (acordao.sumario) {
      children.push(new Paragraph({ children: [] }));
      children.push(
        new Paragraph({
          heading: HeadingLevel.HEADING_2,
          children: [new TextRun({ text: "Sumário", bold: true })],
        }),
      );

      const sumParas = acordao.sumario
        .replace(/\r\n/g, "\n")
        .replace(/\n{3,}/g, "\n\n")
        .trim()
        .split(/\n\n+/);
      for (const p of sumParas) {
        const text = p.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
        if (!text) continue;
        children.push(
          new Paragraph({
            alignment: AlignmentType.JUSTIFIED,
            spacing: { after: 120 },
            children: [new TextRun({ text, size: 22 })],
          }),
        );
      }
    }

    // Texto Integral
    if (acordao.tem_texto_integral && acordao.texto_integral) {
      children.push(new Paragraph({ children: [] }));
      children.push(
        new Paragraph({
          heading: HeadingLevel.HEADING_2,
          children: [new TextRun({ text: "Texto Integral", bold: true })],
        }),
      );

      const textoParas = acordao.texto_integral
        .replace(/\r\n/g, "\n")
        .replace(/\n{3,}/g, "\n\n")
        .trim()
        .split(/\n\n+/);
      for (const p of textoParas) {
        const text = p.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
        if (!text || (text.length <= 2 && /^[\d.,]+$/.test(text))) continue;
        children.push(
          new Paragraph({
            alignment: AlignmentType.JUSTIFIED,
            spacing: { after: 120 },
            children: [new TextRun({ text, size: 21 })],
          }),
        );
      }
    }

    // Footer
    children.push(new Paragraph({ children: [] }));
    children.push(
      new Paragraph({
        children: [
          new TextRun({
            text: `Gerado por Togga · ${new Date().toLocaleDateString("pt-PT")}`,
            size: 16,
            color: "999999",
            italics: true,
          }),
        ],
      }),
    );
    if (acordao.url_original) {
      children.push(
        new Paragraph({
          children: [
            new TextRun({
              text: `Fonte: ${acordao.url_original}`,
              size: 16,
              color: "999999",
              italics: true,
            }),
          ],
        }),
      );
    }

    const doc = new Document({
      sections: [{ children }],
    });

    const blob = await Packer.toBlob(doc);
    const filename = `${acordao.tribunal}_${acordao.processo.replace(/\//g, "-")}.docx`;
    saveAs(blob, filename);
  }, [acordao]);

  return (
    <button
      onClick={generate}
      className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-4 py-2 text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700"
    >
      <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
      </svg>
      DOCX
    </button>
  );
}
