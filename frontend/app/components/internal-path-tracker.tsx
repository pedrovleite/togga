"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef } from "react";

export const LAST_INTERNAL_PATH_KEY = "togga.lastInternalPath";

/**
 * Persists the *previous* full internal location (pathname + query) in
 * sessionStorage on every client-side navigation. Consumers (e.g.
 * BackToSearchLink) read this to route the user back to where they
 * actually came from — including the search query — instead of falling
 * out of the SPA via `router.back()` or losing the filters.
 *
 * Mount once in the root layout (wrapped in Suspense — `useSearchParams`
 * requires it).
 */
function InternalPathTrackerInner() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const previousRef = useRef<string | null>(null);

  useEffect(() => {
    const qs = searchParams.toString();
    const fullPath = qs ? `${pathname}?${qs}` : pathname;
    if (previousRef.current !== null && previousRef.current !== fullPath) {
      try {
        sessionStorage.setItem(LAST_INTERNAL_PATH_KEY, previousRef.current);
      } catch {
        // sessionStorage disabled (private mode, quota) — fall back silently.
      }
    }
    previousRef.current = fullPath;
  }, [pathname, searchParams]);

  return null;
}

export function InternalPathTracker() {
  return (
    <Suspense fallback={null}>
      <InternalPathTrackerInner />
    </Suspense>
  );
}
