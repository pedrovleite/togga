import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Link from "next/link";
import { ThemeToggle } from "./components/theme-toggle";
import { UserMenu } from "./components/user-menu";
import "./globals.css";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Togga — Jurisprudência Portuguesa",
  description:
    "Pesquisa de jurisprudência portuguesa. Acórdãos dos tribunais superiores, finalmente legíveis.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-PT" className={`${inter.variable} h-full antialiased`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: `try{if(localStorage.theme==="dark"||(!localStorage.theme&&matchMedia("(prefers-color-scheme:dark)").matches))document.documentElement.classList.add("dark")}catch(e){}` }} />
      </head>
      <body className="min-h-full flex flex-col bg-background text-foreground">
        <header className="border-b border-neutral-200 dark:border-neutral-800">
          <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4">
            <div className="flex items-center gap-6">
              <Link
                href="/"
                className="text-xl font-bold tracking-tight text-foreground"
              >
                Togga
              </Link>
              <nav className="hidden sm:flex items-center gap-4 text-sm">
                <Link
                  href="/search"
                  className="text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  Pesquisar
                </Link>
                <Link
                  href="/tribunais"
                  className="text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  Tribunais
                </Link>
                <Link
                  href="/estatisticas"
                  className="text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  Estatísticas
                </Link>
                <Link
                  href="/faqs"
                  className="text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  FAQs
                </Link>
                <Link
                  href="/colecoes"
                  className="text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  Coleções
                </Link>
                <Link
                  href="/historico"
                  className="text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  Histórico
                </Link>
              </nav>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle />
              <UserMenu />
            </div>
          </div>
        </header>

        <main className="flex-1">{children}</main>

        <footer className="border-t border-neutral-200 dark:border-neutral-800">
          <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-6 text-sm text-neutral-500">
            <p>Dados de dgsi.pt</p>
            <div className="flex gap-4">
              <Link href="/pro" className="hover:text-foreground">
                Pro
              </Link>
              <a
                href="https://dgsi.pt"
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-foreground"
              >
                DGSI
              </a>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
