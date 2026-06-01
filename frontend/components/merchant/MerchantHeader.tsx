"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { useMerchantAuth } from "@/components/merchant/MerchantAuthProvider";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { fetchMerchantStats } from "@/lib/merchant-api-client";
import { cn } from "@/lib/utils";

export function MerchantHeader() {
  const { merchant, logout } = useMerchantAuth();
  const router = useRouter();
  const [pendingHandoffs, setPendingHandoffs] = useState(0);

  useEffect(() => {
    if (!merchant) return;
    const load = () => {
      void fetchMerchantStats()
        .then((s) => setPendingHandoffs(s.pending_handoffs ?? 0))
        .catch(() => {});
    };
    load();
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, [merchant]);

  return (
    <header className="border-b bg-background">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link href="/merchant" className="font-semibold">
          商家后台
        </Link>
        {merchant ? (
          <nav className="flex items-center gap-2">
            <span className="hidden text-sm text-muted-foreground sm:inline">
              {merchant.display_name}
            </span>
            <Link
              href="/merchant/wallet"
              className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
            >
              钱包
            </Link>
            <Link
              href="/merchant/orders"
              className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
            >
              订单
            </Link>
            <Link
              href="/merchant/knowledge"
              className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
            >
              知识库
            </Link>
            <Link
              href="/merchant/chats"
              className={cn(
                buttonVariants({ variant: "outline", size: "sm" }),
                "relative",
              )}
            >
              客服
              {pendingHandoffs > 0 && (
                <Badge
                  variant="destructive"
                  className="absolute -right-2 -top-2 size-5 justify-center rounded-full p-0 text-[10px]"
                >
                  {pendingHandoffs}
                </Badge>
              )}
            </Link>
            <button
              type="button"
              className={cn(buttonVariants({ variant: "ghost", size: "sm" }))}
              onClick={() => {
                logout();
                router.push("/merchant/login");
              }}
            >
              退出
            </button>
          </nav>
        ) : (
          <Link
            href="/merchant/login"
            className={cn(buttonVariants({ size: "sm" }))}
          >
            登录
          </Link>
        )}
      </div>
    </header>
  );
}
