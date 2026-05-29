"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

// Range corresponde ao min/max real do corpus (validado em prod
// 2026-05-29: SELECT MIN/MAX EXTRACT(YEAR FROM data_sessao) FROM acordaos
// devolveu 1932 e 2026). Quando o corpus crescer para anos anteriores
// (improvável — STJ pré-1932 muito raro), bumpar MIN_YEAR.
const MIN_YEAR = 1932;
const MAX_YEAR = 2026;

interface Props {
  initialFrom?: number;
  initialTo?: number;
}

export function YearRangeSlider({ initialFrom, initialTo }: Props) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const [from, setFrom] = useState(initialFrom ?? MIN_YEAR);
  const [to, setTo] = useState(initialTo ?? MAX_YEAR);
  const [dragging, setDragging] = useState<"from" | "to" | null>(null);

  const sliderRef = useRef<HTMLDivElement>(null);

  // Re-sincroniza state quando URL muda externamente (ex: user clica em
  // facet de tribunal — page rerenders e props mudam).
  useEffect(() => {
    setFrom(initialFrom ?? MIN_YEAR);
    setTo(initialTo ?? MAX_YEAR);
  }, [initialFrom, initialTo]);

  const hasFilter =
    (initialFrom !== undefined && initialFrom !== MIN_YEAR) ||
    (initialTo !== undefined && initialTo !== MAX_YEAR);

  const pushUrl = (newFrom: number, newTo: number) => {
    const params = new URLSearchParams(searchParams.toString());
    if (newFrom !== MIN_YEAR) {
      params.set("year_de", String(newFrom));
    } else {
      params.delete("year_de");
    }
    if (newTo !== MAX_YEAR) {
      params.set("year_ate", String(newTo));
    } else {
      params.delete("year_ate");
    }
    // Filtro novo invalida paginação actual — voltar à página 1.
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  };

  const reset = () => {
    setFrom(MIN_YEAR);
    setTo(MAX_YEAR);
    pushUrl(MIN_YEAR, MAX_YEAR);
  };

  const handlePointerDown = (which: "from" | "to") =>
    (e: React.PointerEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragging(which);
      try {
        e.currentTarget.setPointerCapture(e.pointerId);
      } catch {
        // setPointerCapture pode falhar em alguns browsers/devices
      }
    };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragging || !sliderRef.current) return;
    const rect = sliderRef.current.getBoundingClientRect();
    const pct = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const year = Math.round(MIN_YEAR + pct * (MAX_YEAR - MIN_YEAR));
    if (dragging === "from") {
      setFrom(Math.min(year, to));
    } else {
      setTo(Math.max(year, from));
    }
  };

  const finishDrag = () => {
    if (dragging) {
      setDragging(null);
      pushUrl(from, to);
    }
  };

  // Keyboard support (arrow keys) — accessibility.
  const handleKey = (which: "from" | "to") => (e: React.KeyboardEvent) => {
    const step = e.shiftKey ? 10 : 1;
    let nextFrom = from;
    let nextTo = to;
    if (e.key === "ArrowLeft" || e.key === "ArrowDown") {
      if (which === "from") nextFrom = Math.max(MIN_YEAR, from - step);
      else nextTo = Math.max(from, to - step);
    } else if (e.key === "ArrowRight" || e.key === "ArrowUp") {
      if (which === "from") nextFrom = Math.min(to, from + step);
      else nextTo = Math.min(MAX_YEAR, to + step);
    } else {
      return;
    }
    e.preventDefault();
    setFrom(nextFrom);
    setTo(nextTo);
    pushUrl(nextFrom, nextTo);
  };

  const fromPct = ((from - MIN_YEAR) / (MAX_YEAR - MIN_YEAR)) * 100;
  const toPct = ((to - MIN_YEAR) / (MAX_YEAR - MIN_YEAR)) * 100;

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-xs">
        <h2 className="font-semibold text-neutral-500">Ano</h2>
        {hasFilter && (
          <button
            type="button"
            onClick={reset}
            className="text-neutral-400 underline-offset-2 hover:text-neutral-600 hover:underline dark:hover:text-neutral-200"
          >
            Limpar
          </button>
        )}
      </div>

      <div
        ref={sliderRef}
        className="relative h-6 touch-none select-none"
        onPointerMove={handlePointerMove}
        onPointerUp={finishDrag}
        onPointerCancel={finishDrag}
      >
        {/* track */}
        <div className="absolute inset-x-0 top-2 h-2 rounded-full bg-neutral-200 dark:bg-neutral-800" />
        {/* active range */}
        <div
          className="absolute top-2 h-2 rounded-full bg-neutral-900 dark:bg-neutral-100"
          style={{
            left: `${fromPct}%`,
            width: `${Math.max(0, toPct - fromPct)}%`,
          }}
        />
        {/* from thumb */}
        <div
          role="slider"
          aria-label="Ano de"
          aria-valuemin={MIN_YEAR}
          aria-valuemax={MAX_YEAR}
          aria-valuenow={from}
          tabIndex={0}
          className="absolute top-0 size-6 -translate-x-1/2 cursor-grab rounded-full border-2 border-neutral-900 bg-white shadow active:cursor-grabbing dark:border-neutral-100 dark:bg-neutral-900"
          style={{ left: `${fromPct}%` }}
          onPointerDown={handlePointerDown("from")}
          onKeyDown={handleKey("from")}
        />
        {/* to thumb */}
        <div
          role="slider"
          aria-label="Ano até"
          aria-valuemin={MIN_YEAR}
          aria-valuemax={MAX_YEAR}
          aria-valuenow={to}
          tabIndex={0}
          className="absolute top-0 size-6 -translate-x-1/2 cursor-grab rounded-full border-2 border-neutral-900 bg-white shadow active:cursor-grabbing dark:border-neutral-100 dark:bg-neutral-900"
          style={{ left: `${toPct}%` }}
          onPointerDown={handlePointerDown("to")}
          onKeyDown={handleKey("to")}
        />
      </div>

      <div className="flex justify-between text-xs text-neutral-600 dark:text-neutral-400">
        <span>{from}</span>
        <span>{to}</span>
      </div>
    </div>
  );
}
