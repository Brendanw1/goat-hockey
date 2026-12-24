"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Hub" },
  { href: "/eras", label: "Eras" },
  { href: "/periods", label: "Periods" },
  { href: "/shots", label: "Shots" },
  { href: "/stats", label: "Stats" },
  { href: "/leaders", label: "Leaders" },
  { href: "/rankings", label: "Rankings" },
  { href: "/compare", label: "Compare" },
  { href: "/rapm", label: "RAPM" },
  { href: "/odds", label: "Odds" },
  { href: "/lines", label: "Lines" },
  { href: "/teams", label: "Teams" },
  { href: "/styles", label: "Styles" },
  { href: "/methods", label: "Methods" },
];

export function Nav() {
  const path = usePathname();
  return (
    <nav className="border-b border-border-subtle sticky top-0 z-10 backdrop-blur bg-surface-0/80">
      <div className="mx-auto max-w-6xl px-4 h-12 flex items-center gap-6">
        <Link href="/" className="font-display text-lg tracking-wide glow-ice text-ice shrink-0 whitespace-nowrap">
          GOAT HOCKEY
        </Link>
        <div className="flex gap-3 text-xs min-w-0 overflow-x-auto [scrollbar-width:none]">
          {LINKS.map((l) => {
            const active = l.href === "/" ? path === "/" : path.startsWith(l.href);
            return (
              <Link key={l.href} href={l.href}
                className={`uppercase tracking-wider py-1 border-b -mb-px transition-colors ${
                  active ? "text-ice border-ice" : "text-text-secondary border-transparent hover:text-text-primary"
                }`}>
                {l.label}
              </Link>
            );
          })}
        </div>
        <div className="ml-auto text-[10px] text-text-dim tabular hidden xl:block shrink-0">
          validated · 1988–2026
        </div>
      </div>
    </nav>
  );
}
