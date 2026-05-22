"use client";

import Link from "next/link";
import { usePublicConfig } from "../lib/use-config";

export function Footer() {
  const config = usePublicConfig();

  return (
    <footer className="border-t border-neutral-200 dark:border-neutral-800">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2 px-4 py-6 text-sm text-neutral-500 dark:text-neutral-400">
        <p>Dados de dgsi.pt</p>
        <div className="flex flex-wrap gap-4">
          {!config?.beta_mode && (
            <Link href="/pro" className="hover:text-foreground">
              Pro
            </Link>
          )}
          <Link href="/privacidade" className="hover:text-foreground">
            Privacidade
          </Link>
          <Link href="/termos" className="hover:text-foreground">
            Termos
          </Link>
          <Link href="/cookies" className="hover:text-foreground">
            Cookies
          </Link>
          <a
            href="mailto:togga.law@gmail.com?subject=Pedido%20de%20remo%C3%A7%C3%A3o"
            className="hover:text-foreground"
          >
            Pedidos de remoção
          </a>
          <a
            href="https://www.dgsi.pt/"
            target="_blank"
            rel="noopener noreferrer"
            className="hover:text-foreground"
          >
            DGSI
          </a>
        </div>
      </div>
    </footer>
  );
}
