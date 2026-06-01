import Link from "next/link";

import { HeaderNav } from "@/components/layout/HeaderNav";

export function Header() {
  return (
    <header className="border-b bg-background/80 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-sm text-primary-foreground">
            AI
          </span>
          <span>GPU Commerce</span>
        </Link>
        <HeaderNav />
      </div>
    </header>
  );
}
