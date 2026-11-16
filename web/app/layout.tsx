import type { Metadata } from "next";
import { Lato, Be_Vietnam_Pro } from "next/font/google";
import localFont from "next/font/local";
import { Nav } from "@/components/nav";
import "@/styles/globals.css";

/**
 * Same three faces as the baseball and hoops siblings, self-hosted for the
 * same reason — fonts are the cheapest thing to share between the apps and
 * the most expensive to get subtly wrong. Wremena provenance and licensing
 * check: app/fonts/README.md (copied from the siblings' shared face).
 */
const lato = Lato({
  subsets: ["latin"],
  weight: ["300", "400", "700", "900"],
  display: "swap",
  variable: "--font-lato",
});

const beVietnamPro = Be_Vietnam_Pro({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
  display: "swap",
  variable: "--font-be-vietnam-pro",
});

const wremena = localFont({
  src: "./fonts/Wremena-Regular.woff",
  display: "swap",
  preload: false,
  adjustFontFallback: false,
  variable: "--font-wremena",
});

export const metadata: Metadata = {
  title: {
    default: "GOAT Hockey — NHL research on public data",
    template: "%s — GOAT Hockey",
  },
  description:
    "Public-data hockey research: validated game results 1988–2026, era analytics, schedule effects, and pre-registered reads for the NHL.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${lato.variable} ${beVietnamPro.variable} ${wremena.variable}`}>
      <body className="min-h-screen antialiased">
        <Nav />
        <main className="mx-auto max-w-6xl px-4 pb-16">{children}</main>
      </body>
    </html>
  );
}
