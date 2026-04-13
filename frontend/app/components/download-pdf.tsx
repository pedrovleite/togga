"use client";

import { useCallback } from "react";
import type { AcordaoDetail } from "../lib/api";

export function DownloadPdf({ acordao }: { acordao: AcordaoDetail }) {
  const generate = useCallback(async () => {
    const { jsPDF } = await import("jspdf");
    const doc = new jsPDF({ unit: "mm", format: "a4" });

    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const marginLeft = 20;
    const marginRight = 20;
    const marginTop = 25;
    const marginBottom = 20;
    const contentWidth = pageWidth - marginLeft - marginRight;
    let y = marginTop;

    function checkPage(needed: number) {
      if (y + needed > pageHeight - marginBottom) {
        doc.addPage();
        y = marginTop;
      }
    }

    function addText(
      text: string,
      size: number,
      style: "normal" | "bold" | "italic" = "normal",
      spacing = 1.4,
    ) {
      doc.setFontSize(size);
      doc.setFont("helvetica", style);
      const lines = doc.splitTextToSize(text, contentWidth);
      const lineHeight = (size * spacing) / doc.internal.scaleFactor;
      for (const line of lines) {
        checkPage(lineHeight);
        doc.text(line, marginLeft, y);
        y += lineHeight;
      }
    }

    function addSeparator() {
      checkPage(8);
      y += 3;
      doc.setDrawColor(200, 200, 200);
      doc.line(marginLeft, y, pageWidth - marginRight, y);
      y += 5;
    }

    // --- Header ---
    addText(acordao.tribunal_nome, 10, "normal");
    y += 1;
    addText(`Processo: ${acordao.processo}`, 14, "bold");
    y += 2;

    // --- Metadados ---
    const meta: [string, string][] = [];
    if (acordao.relator) meta.push(["Relator", acordao.relator]);
    if (acordao.data_sessao)
      meta.push([
        "Data da Sessão",
        new Date(acordao.data_sessao).toLocaleDateString("pt-PT", {
          year: "numeric",
          month: "long",
          day: "numeric",
        }),
      ]);
    if (acordao.votacao) meta.push(["Votação", acordao.votacao]);
    if (acordao.meio_processual)
      meta.push(["Meio Processual", acordao.meio_processual]);
    if (acordao.decisao_resumo)
      meta.push(["Decisão", acordao.decisao_resumo]);
    if (acordao.area_tematica)
      meta.push(["Área Temática", acordao.area_tematica]);
    if (acordao.seccao) meta.push(["Secção", acordao.seccao]);

    for (const [label, value] of meta) {
      checkPage(8);
      doc.setFontSize(8);
      doc.setFont("helvetica", "bold");
      doc.setTextColor(120, 120, 120);
      doc.text(label.toUpperCase(), marginLeft, y);
      y += 3.5;
      doc.setFontSize(10);
      doc.setFont("helvetica", "normal");
      doc.setTextColor(30, 30, 30);
      const valueLines = doc.splitTextToSize(value, contentWidth);
      for (const vl of valueLines) {
        checkPage(5);
        doc.text(vl, marginLeft, y);
        y += 4;
      }
      y += 1;
    }

    // --- Descritores ---
    if (acordao.descritores.length > 0) {
      checkPage(10);
      y += 2;
      doc.setFontSize(8);
      doc.setFont("helvetica", "italic");
      doc.setTextColor(100, 100, 100);
      const descText = acordao.descritores.join(" · ");
      const descLines = doc.splitTextToSize(descText, contentWidth);
      for (const dl of descLines) {
        checkPage(4);
        doc.text(dl, marginLeft, y);
        y += 3.5;
      }
    }

    doc.setTextColor(30, 30, 30);

    // --- Sumário ---
    if (acordao.sumario) {
      addSeparator();
      addText("SUMÁRIO", 9, "bold");
      y += 2;
      // Clean up excessive newlines
      const cleanSumario = acordao.sumario
        .replace(/\r\n/g, "\n")
        .replace(/\n{3,}/g, "\n\n")
        .trim();
      addText(cleanSumario, 10, "normal", 1.5);
    }

    // --- Texto Integral ---
    if (acordao.tem_texto_integral && acordao.texto_integral) {
      addSeparator();
      addText("TEXTO INTEGRAL", 9, "bold");
      y += 2;
      const cleanTexto = acordao.texto_integral
        .replace(/\r\n/g, "\n")
        .replace(/\n{3,}/g, "\n\n")
        .trim();

      // Split by paragraphs for better formatting
      const paragraphs = cleanTexto.split(/\n\n+/);
      for (const para of paragraphs) {
        const trimmed = para.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
        if (!trimmed) continue;
        if (trimmed.length <= 2 && /^[\d.,]+$/.test(trimmed)) continue;
        addText(trimmed, 9.5, "normal", 1.5);
        y += 2;
      }
    }

    // --- Footer ---
    addSeparator();
    doc.setFontSize(7);
    doc.setFont("helvetica", "italic");
    doc.setTextColor(150, 150, 150);
    checkPage(6);
    doc.text(
      `Gerado por Togga · ${new Date().toLocaleDateString("pt-PT")}`,
      marginLeft,
      y,
    );
    if (acordao.url_original) {
      y += 3;
      doc.text(`Fonte: ${acordao.url_original}`, marginLeft, y);
    }

    // Save
    const filename = `${acordao.tribunal}_${acordao.processo.replace(/\//g, "-")}.pdf`;
    doc.save(filename);
  }, [acordao]);

  return (
    <button
      onClick={generate}
      className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-4 py-2 text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700"
    >
      <svg
        className="h-4 w-4"
        fill="none"
        stroke="currentColor"
        viewBox="0 0 24 24"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
        />
      </svg>
      Descarregar PDF
    </button>
  );
}
