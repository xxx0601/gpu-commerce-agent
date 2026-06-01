"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import { useAuth } from "@/components/auth/AuthProvider";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function HeaderNav() {
  const { user, loading, logout } = useAuth();
  const router = useRouter();

  if (loading) {
    return <span className="text-sm text-muted-foreground">…</span>;
  }

  if (!user) {
    return (
      <nav className="flex items-center gap-2">
        <Link
          href="/merchant/login"
          className={cn(buttonVariants({ variant: "ghost", size: "sm" }))}
        >
          商家入口
        </Link>
        <Link
          href="/login"
          className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
        >
          登录
        </Link>
        <Link href="/register" className={cn(buttonVariants({ size: "sm" }))}>
          注册
        </Link>
      </nav>
    );
  }

  return (
    <nav className="flex items-center gap-2">
      <span className="hidden text-sm text-muted-foreground sm:inline">
        {user.display_name}（{user.username}）
      </span>
      <Link
        href="/wallet"
        className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
      >
        钱包
      </Link>
      <Link
        href="/orders"
        className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
      >
        我的订单
      </Link>
      <Link
        href="/account/password"
        className={cn(buttonVariants({ variant: "ghost", size: "sm" }))}
      >
        修改密码
      </Link>
      <button
        type="button"
        className={cn(buttonVariants({ variant: "ghost", size: "sm" }))}
        onClick={() => {
          logout();
          router.push("/");
          router.refresh();
        }}
      >
        退出
      </button>
    </nav>
  );
}
