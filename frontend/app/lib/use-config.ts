"use client";

import { useEffect, useState } from "react";

interface PublicConfig {
  beta_mode: boolean;
}

let cached: PublicConfig | null = null;

export function usePublicConfig(): PublicConfig | null {
  const [config, setConfig] = useState<PublicConfig | null>(cached);

  useEffect(() => {
    if (cached) return;
    fetch("/api/config")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) {
          cached = data;
          setConfig(data);
        }
      })
      .catch(() => null);
  }, []);

  return config;
}
