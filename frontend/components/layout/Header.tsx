"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Command Center" },
  { href: "/squads/", label: "Squad & Purse" },
];

export default function Header() {
  const path = usePathname();
  return (
    <header className="border-b border-line">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-6 py-4">
        <h1 className="text-2xl">
          Purse<span className="text-gold">Sense</span>
          <span className="ml-3 font-sans text-xs text-muted">IPL 2027 auction fan consensus</span>
        </h1>
        <nav className="flex gap-6 text-sm">
          {LINKS.map((link) => {
            const active = path === link.href || `${path}/` === link.href;
            return (
              <Link key={link.href} href={link.href} aria-current={active ? "page" : undefined}
                className={active ? "border-b-2 border-gold pb-1" : "pb-1 text-muted hover:text-ink"}>
                {link.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
