"use client";

import { useCallback } from "react";
import type { AcordaoDetail } from "../lib/api";
import { formatDataSessaoLong } from "../lib/format-date";
import { Overlay, OverlayClose, OverlayContent, OverlayTrigger } from "./overlay";

type Format = "pdf" | "pdf-justify" | "docx";

export function DownloadButton({ acordao }: { acordao: AcordaoDetail }) {
  const generate = useCallback(
    async (format: Format) => {
      if (format === "docx") {
        await generateDocx(acordao);
      } else {
        await generatePdf(acordao, format === "pdf-justify");
      }
    },
    [acordao],
  );

  return (
    <Overlay>
      <OverlayTrigger asChild>
        <button
          aria-label="Descarregar este acórdão"
          className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border border-neutral-300 bg-white text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700 dark:focus-visible:ring-white h-11 w-11 sm:h-auto sm:w-auto sm:px-4 sm:py-2"
        >
          <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <span className="hidden sm:inline">Descarregar</span>
        </button>
      </OverlayTrigger>

      <OverlayContent title="Escolher formato">
        <div className="mt-3 space-y-1">
          <OverlayClose asChild>
            <button
              onClick={() => generate("pdf")}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm transition hover:bg-neutral-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:hover:bg-neutral-800 dark:focus-visible:ring-white"
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-red-100 text-[10px] font-bold text-red-700 dark:bg-red-900 dark:text-red-300" aria-hidden="true">PDF</span>
              <div>
                <p className="font-medium text-neutral-800 dark:text-neutral-200">PDF</p>
                <p className="text-xs text-neutral-500">Alinhado à esquerda</p>
              </div>
            </button>
          </OverlayClose>

          <OverlayClose asChild>
            <button
              onClick={() => generate("pdf-justify")}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm transition hover:bg-neutral-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:hover:bg-neutral-800 dark:focus-visible:ring-white"
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-red-100 text-[10px] font-bold text-red-700 dark:bg-red-900 dark:text-red-300" aria-hidden="true">PDF</span>
              <div>
                <p className="font-medium text-neutral-800 dark:text-neutral-200">PDF justificado</p>
                <p className="text-xs text-neutral-500">Texto distribuído</p>
              </div>
            </button>
          </OverlayClose>

          <OverlayClose asChild>
            <button
              onClick={() => generate("docx")}
              className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm transition hover:bg-neutral-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:hover:bg-neutral-800 dark:focus-visible:ring-white"
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-blue-100 text-[10px] font-bold text-blue-700 dark:bg-blue-900 dark:text-blue-300" aria-hidden="true">DOC</span>
              <div>
                <p className="font-medium text-neutral-800 dark:text-neutral-200">Word (DOCX)</p>
                <p className="text-xs text-neutral-500">Editável, justificado</p>
              </div>
            </button>
          </OverlayClose>
        </div>
      </OverlayContent>
    </Overlay>
  );
}

// --- PDF Generation ---

async function generatePdf(acordao: AcordaoDetail, justify: boolean) {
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
    const lines: string[] = doc.splitTextToSize(text, contentWidth);
    const lineHeight = (size * spacing) / doc.internal.scaleFactor;

    for (let li = 0; li < lines.length; li++) {
      const line = lines[li];
      checkPage(lineHeight);
      const isLastLine = li === lines.length - 1;

      if (justify && !isLastLine && line.trim().length > 0) {
        const words = line.split(/\s+/).filter(Boolean);
        if (words.length > 1) {
          const totalTextWidth = words.reduce((sum, w) => sum + doc.getTextWidth(w), 0);
          const spacePerGap = (contentWidth - totalTextWidth) / (words.length - 1);
          let x = marginLeft;
          for (let wi = 0; wi < words.length; wi++) {
            doc.text(words[wi], x, y);
            x += doc.getTextWidth(words[wi]) + spacePerGap;
          }
        } else {
          doc.text(line, marginLeft, y);
        }
      } else {
        doc.text(line, marginLeft, y);
      }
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

  // Header
  addText(acordao.tribunal_nome, 10, "normal");
  y += 1;
  addText(`Processo: ${acordao.processo}`, 14, "bold");
  y += 2;

  // Metadados
  const meta: [string, string][] = [];
  if (acordao.relator) meta.push(["Relator", acordao.relator]);
  if (acordao.data_sessao) {
    const dateLabel = formatDataSessaoLong(acordao.data_sessao, acordao.data_sessao_precisao);
    if (dateLabel) {
      const label = acordao.data_sessao_precisao === "year_only" ? "Ano" : "Data da Sessão";
      meta.push([label, dateLabel]);
    }
  }
  if (acordao.votacao) meta.push(["Votação", acordao.votacao]);
  if (acordao.meio_processual) meta.push(["Meio Processual", acordao.meio_processual]);
  if (acordao.decisao_resumo) meta.push(["Decisão", acordao.decisao_resumo]);
  if (acordao.area_tematica) meta.push(["Área Temática", acordao.area_tematica]);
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

  // Descritores
  if (acordao.descritores.length > 0) {
    checkPage(10);
    y += 2;
    doc.setFontSize(8);
    doc.setFont("helvetica", "italic");
    doc.setTextColor(100, 100, 100);
    const descLines = doc.splitTextToSize(acordao.descritores.join(" · "), contentWidth);
    for (const dl of descLines) {
      checkPage(4);
      doc.text(dl, marginLeft, y);
      y += 3.5;
    }
  }

  doc.setTextColor(30, 30, 30);

  // Sumário
  if (acordao.sumario) {
    addSeparator();
    addText("SUMÁRIO", 9, "bold");
    y += 2;
    addText(acordao.sumario.replace(/\r\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim(), 10, "normal", 1.5);
  }

  // Texto Integral
  if (acordao.tem_texto_integral && acordao.texto_integral) {
    addSeparator();
    addText("TEXTO INTEGRAL", 9, "bold");
    y += 2;
    const paragraphs = acordao.texto_integral.replace(/\r\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim().split(/\n\n+/);
    for (const para of paragraphs) {
      const trimmed = para.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
      if (!trimmed || (trimmed.length <= 2 && /^[\d.,]+$/.test(trimmed))) continue;
      addText(trimmed, 9.5, "normal", 1.5);
      y += 2;
    }
  }

  // Footer
  addSeparator();
  doc.setFontSize(7);
  doc.setFont("helvetica", "italic");
  doc.setTextColor(150, 150, 150);
  checkPage(6);
  doc.text(`Gerado por Togga · ${new Date().toLocaleDateString("pt-PT")}`, marginLeft, y);
  if (acordao.url_original) {
    y += 3;
    doc.text(`Fonte: ${acordao.url_original}`, marginLeft, y);
  }

  doc.save(`${acordao.tribunal}_${acordao.processo.replace(/\//g, "-")}.pdf`);
}

// --- DOCX Generation ---

async function generateDocx(acordao: AcordaoDetail) {
  const { Document, Paragraph, TextRun, HeadingLevel, AlignmentType, Packer } = await import("docx");
  const { saveAs } = await import("file-saver");

  const date = formatDataSessaoLong(acordao.data_sessao, acordao.data_sessao_precisao) ?? "";
  const dateLabel = acordao.data_sessao_precisao === "year_only" ? "Ano" : "Data da Sessão";

  const children: InstanceType<typeof Paragraph>[] = [];

  children.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: `Processo ${acordao.processo}`, bold: true })] }));
  children.push(new Paragraph({ children: [new TextRun({ text: acordao.tribunal_nome, italics: true, size: 22 })] }));
  children.push(new Paragraph({ children: [] }));

  const meta: [string, string][] = [];
  if (acordao.relator) meta.push(["Relator", acordao.relator]);
  if (date) meta.push([dateLabel, date]);
  if (acordao.votacao) meta.push(["Votação", acordao.votacao]);
  if (acordao.meio_processual) meta.push(["Meio Processual", acordao.meio_processual]);
  if (acordao.decisao_resumo) meta.push(["Decisão", acordao.decisao_resumo]);
  if (acordao.area_tematica) meta.push(["Área Temática", acordao.area_tematica]);

  for (const [label, value] of meta) {
    children.push(new Paragraph({ children: [new TextRun({ text: `${label}: `, bold: true, size: 20 }), new TextRun({ text: value, size: 20 })] }));
  }

  if (acordao.descritores.length > 0) {
    children.push(new Paragraph({ children: [] }));
    children.push(new Paragraph({ children: [new TextRun({ text: acordao.descritores.join(" · "), italics: true, size: 18, color: "666666" })] }));
  }

  if (acordao.sumario) {
    children.push(new Paragraph({ children: [] }));
    children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "Sumário", bold: true })] }));
    for (const p of acordao.sumario.replace(/\r\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim().split(/\n\n+/)) {
      const text = p.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
      if (text) children.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 }, children: [new TextRun({ text, size: 22 })] }));
    }
  }

  if (acordao.tem_texto_integral && acordao.texto_integral) {
    children.push(new Paragraph({ children: [] }));
    children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: "Texto Integral", bold: true })] }));
    for (const p of acordao.texto_integral.replace(/\r\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim().split(/\n\n+/)) {
      const text = p.replace(/\n/g, " ").replace(/\s+/g, " ").trim();
      if (text && !(text.length <= 2 && /^[\d.,]+$/.test(text)))
        children.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 }, children: [new TextRun({ text, size: 21 })] }));
    }
  }

  children.push(new Paragraph({ children: [] }));
  children.push(new Paragraph({ children: [new TextRun({ text: `Gerado por Togga · ${new Date().toLocaleDateString("pt-PT")}`, size: 16, color: "999999", italics: true })] }));
  if (acordao.url_original)
    children.push(new Paragraph({ children: [new TextRun({ text: `Fonte: ${acordao.url_original}`, size: 16, color: "999999", italics: true })] }));

  const blob = await Packer.toBlob(new Document({ sections: [{ children }] }));
  saveAs(blob, `${acordao.tribunal}_${acordao.processo.replace(/\//g, "-")}.docx`);
}
