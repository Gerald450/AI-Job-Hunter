"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { ThemeToggle } from "@/components/theme/theme";
import { cn } from "@/lib/utils";

const LINKS = [
  { href: "/", label: "Jobs" },
  { href: "/conferences", label: "Conferences" },
  { href: "/applications", label: "Applications" },
  { href: "/reachout", label: "Reach Out" },
] as const;

export function AppNav() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-zinc-200/80 bg-[#f6f6f4]/80 backdrop-blur-xl">
      <div className="mx-auto grid w-full max-w-6xl grid-cols-[1fr_auto] items-center gap-3 px-4 py-3 sm:flex sm:h-16 sm:px-6 sm:py-0">
        <Link href="/" className="flex w-fit items-center gap-2.5">
          <span className="grid size-8 place-items-center rounded-lg bg-zinc-950 text-[11px] font-semibold tracking-tight text-white">
            JH
          </span>
          <span className="text-sm font-semibold tracking-tight text-zinc-950">
            Job Hunter
          </span>
        </Link>
        <ThemeToggle className="sm:order-3" />
        <nav
          className="col-span-2 grid w-full grid-cols-2 gap-0.5 rounded-[1.25rem] bg-white p-1 shadow-sm ring-1 ring-zinc-200 sm:order-2 sm:ml-auto sm:flex sm:w-auto sm:rounded-full"
          aria-label="Primary"
        >
          {LINKS.map((link) => {
            const active =
              link.href === "/"
                ? pathname === "/"
                : pathname === link.href ||
                  pathname.startsWith(`${link.href}/`);
            return (
              <Link
                key={link.href}
                href={link.href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "rounded-full px-3 py-1.5 text-center text-sm font-medium transition-colors",
                  active
                    ? "bg-zinc-950 text-white"
                    : "text-zinc-500 hover:text-zinc-950",
                )}
              >
                {link.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
