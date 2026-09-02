import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Link from "next/link";
import { EmailVerificationBanner } from "./components/email-verification-banner";
import { Footer } from "./components/footer";
import { InternalPathTracker } from "./components/internal-path-tracker";
import { MobileNav } from "./components/mobile-nav";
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
  openGraph: {
    title: "Togga — Jurisprudência Portuguesa",
    description: "Pesquisa de jurisprudência portuguesa. Acórdãos dos tribunais superiores, finalmente legíveis.",
    url: "https://togga.pt",
    siteName: "Togga",
    images: [{ url: "https://togga.pt/og-image.png", width: 1200, height: 630 }],
    locale: "pt_PT",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Togga — Jurisprudência Portuguesa",
    description: "Pesquisa de jurisprudência portuguesa. Acórdãos dos tribunais superiores, finalmente legíveis.",
    images: ["https://togga.pt/og-image.png"],
  },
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
        <InternalPathTracker />
        <header className="border-b border-neutral-200 dark:border-neutral-800">
          <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4">
            <div className="flex items-center gap-3 sm:gap-6">
              <MobileNav />
              <Link
                href="/"
                className="text-xl font-bold tracking-tight text-foreground"
              >
                Togga
              </Link>
              <nav className="hidden lg:flex items-center gap-4 text-sm">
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
                <Link
                  href="/alertas"
                  className="text-neutral-600 hover:text-foreground dark:text-neutral-400"
                >
                  Alertas
                </Link>
              </nav>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle />
              <UserMenu />
            </div>
          </div>
        </header>

        <EmailVerificationBanner />

        <main id="main-content" className="flex-1">{children}</main>

        <Footer />
      </body>
    </html>
  );
}
