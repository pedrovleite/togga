"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

export const LAST_INTERNAL_PATH_KEY = "togga.lastInternalPath";

/**
 * Persists the *previous* internal pathname in sessionStorage on every
 * client-side navigation. Consumers (e.g. BackToSearchLink) read this to
 * route the user back to where they actually came from instead of falling
 * out of the SPA via `router.back()`.
 *
 * Mount once in the root layout.
 */
export function InternalPathTracker() {
  const pathname = usePathname();
  const previousRef = useRef<string | null>(null);

  useEffect(() => {
    if (previousRef.current !== null) {
      try {
        sessionStorage.setItem(LAST_INTERNAL_PATH_KEY, previousRef.current);
      } catch {
        // sessionStorage disabled (private mode, quota) — fall back silently.
      }
    }
    previousRef.current = pathname;
  }, [pathname]);

  return null;
}
