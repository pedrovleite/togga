"use client";

import { useEffect, useRef, useState } from "react";
import type { TocItem } from "../lib/toc";

/**
 * Sticky table of contents next to the acórdão article. Only renders in
 * ≥lg viewports and only when there are ≥3 headings — Story 5.3 acceptance.
 *
 * The active link is driven by an IntersectionObserver tuned so the
 * heading that "owns" the current viewport (~80px from top) is selected.
 */
export function TocScrollSpy({ items }: { items: TocItem[] }) {
  const [activeId, setActiveId] = useState<string | null>(items[0]?.id ?? null);
  const navRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (items.length === 0) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort(
            (a, b) =>
              a.target.getBoundingClientRect().top -
              b.target.getBoundingClientRect().top,
          );
        if (visible.length > 0) {
          setActiveId((visible[0].target as HTMLElement).id);
        }
      },
      { rootMargin: "-80px 0px -65% 0px", threshold: 0 },
    );

    const observed: Element[] = [];
    for (const item of items) {
      const el = document.getElementById(item.id);
      if (el) {
        observer.observe(el);
        observed.push(el);
      }
    }
    return () => observer.disconnect();
  }, [items]);

  // Keep the active link in view inside the sticky panel.
  useEffect(() => {
    if (!activeId || !navRef.current) return;
    const link = navRef.current.querySelector<HTMLAnchorElement>(
      `a[href="#${CSS.escape(activeId)}"]`,
    );
    link?.scrollIntoView({ block: "nearest" });
  }, [activeId]);

  if (items.length < 3) return null;

  return (
    <nav
      ref={navRef}
      aria-label="Índice do acórdão"
      className="hidden lg:block lg:w-56 lg:shrink-0"
    >
      <div className="sticky top-20 max-h-[calc(100vh-6rem)] overflow-y-auto pr-3 text-sm">
        <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-neutral-500">
          Índice
        </p>
        <ul className="space-y-1.5">
          {items.map((item) => {
            const active = activeId === item.id;
            return (
              <li key={item.id}>
                <a
                  href={`#${item.id}`}
                  aria-current={active ? "true" : undefined}
                  className={`block rounded py-0.5 leading-snug transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:focus-visible:ring-white ${
                    active
                      ? "font-semibold text-foreground"
                      : "text-neutral-500 hover:text-foreground dark:text-neutral-400"
                  }`}
                >
                  {item.text}
                </a>
              </li>
            );
          })}
        </ul>
      </div>
    </nav>
  );
}
