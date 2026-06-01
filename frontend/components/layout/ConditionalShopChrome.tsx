"use client";

import { usePathname } from "next/navigation";

export function ConditionalShopChrome({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  if (pathname.startsWith("/merchant")) {
    return null;
  }
  return <>{children}</>;
}
