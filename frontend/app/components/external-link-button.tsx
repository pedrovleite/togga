import type { ReactNode } from "react";

/**
 * Anchor styled to match the header action buttons (Cite/Save/Download).
 * - Always opens in a new tab (`target="_blank"`).
 * - In mobile (<sm), collapses to 44×44 icon-only (matches Story 1.4).
 * - Caller supplies the SVG icon as `icon` and accessible `ariaLabel`.
 */
export function ExternalLinkButton({
  href,
  label,
  ariaLabel,
  icon,
}: {
  href: string;
  /** Visible text in ≥sm. Hidden in <sm — only icon remains. */
  label: string;
  ariaLabel: string;
  icon: ReactNode;
}) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={ariaLabel}
      className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border border-neutral-300 bg-white text-sm font-medium text-neutral-700 shadow-sm transition hover:bg-neutral-50 hover:border-neutral-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:border-neutral-600 dark:bg-neutral-800 dark:text-neutral-300 dark:hover:bg-neutral-700 dark:focus-visible:ring-white h-11 w-11 sm:h-auto sm:w-auto sm:px-4 sm:py-2"
    >
      {icon}
      <span className="hidden sm:inline">{label}</span>
    </a>
  );
}

/**
 * Pre-built icon for "open external page" (boxed arrow).
 * Sized to match the existing header buttons.
 */
export function ExternalLinkIcon() {
  return (
    <svg
      className="h-4 w-4"
      fill="none"
      stroke="currentColor"
      viewBox="0 0 24 24"
      aria-hidden="true"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
      />
    </svg>
  );
}
