"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { RequireMerchant } from "@/components/merchant/RequireMerchant";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { buttonVariants } from "@/components/ui/button";
import {
  fetchMerchantStats,
  fetchMerchantWallet,
  type MerchantStats,
  type MerchantWalletInfo,
} from "@/lib/merchant-api-client";
import { cn } from "@/lib/utils";

export function MerchantDashboard() {
  return (
    <RequireMerchant>
      <DashboardContent />
    </RequireMerchant>
  );
}

function DashboardContent() {
  const [stats, setStats] = useState<MerchantStats | null>(null);
  const [wallet, setWallet] = useState<MerchantWalletInfo | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([fetchMerchantStats(), fetchMerchantWallet()])
      .then(([s, w]) => {
        setStats(s);
        setWallet(w);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "加载失败"),
      );
  }, []);

  return (
    <div className="mx-auto max-w-4xl flex-1 px-4 py-8 sm:px-6">
      <h1 className="mb-6 text-2xl font-bold">商家概览</h1>
      {error && <p className="mb-4 text-sm text-destructive">{error}</p>}
      <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard
          label="总金额"
          value={wallet ? `¥${wallet.total_balance.toFixed(2)}` : "—"}
        />
        <StatCard
          label="可提现"
          value={wallet ? `¥${wallet.withdrawable_balance.toFixed(2)}` : "—"}
        />
        <StatCard
          label="冻结中"
          value={wallet ? `¥${wallet.frozen_balance.toFixed(2)}` : "—"}
        />
        <StatCard label="订单总数" value={stats?.total_orders} />
        <StatCard label="待支付" value={stats?.pending_orders} />
        <StatCard label="在途订单" value={stats?.paid_orders} />
        <StatCard label="已完成" value={stats?.completed_orders} />
        <StatCard label="在售商品" value={stats?.total_products} />
        <StatCard
          label="待处理人工工单"
          value={stats?.pending_handoffs ?? 0}
        />
        <StatCard
          label="AI 自动拦截改址"
          value={stats?.auto_intercept_count ?? 0}
        />
        <StatCard
          label="AI 自动退款"
          value={stats?.auto_refund_count ?? 0}
        />
      </div>
      <p className="mb-6 text-sm text-muted-foreground">
        「自动拦截改址」：买家付款后、确认收货前，AI 识别改地址并联系快递拦截。
        「自动退款」：退款助手审核通过并自动执行退款的笔数（不含商家手动退款）。
      </p>
      <div className="flex flex-wrap gap-3">
        <Link href="/merchant/wallet" className={cn(buttonVariants())}>
          钱包与提现
        </Link>
        <Link href="/merchant/orders" className={cn(buttonVariants({ variant: "outline" }))}>
          全部订单
        </Link>
        <Link
          href="/merchant/knowledge"
          className={cn(buttonVariants({ variant: "outline" }))}
        >
          知识库管理
        </Link>
        <Link
          href="/merchant/chats"
          className={cn(buttonVariants({ variant: "outline" }))}
        >
          玩家对话记录
        </Link>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
}: {
  label: string;
  value: string | number | undefined;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">
          {label}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-2xl font-bold tabular-nums">{value ?? "—"}</p>
      </CardContent>
    </Card>
  );
}
