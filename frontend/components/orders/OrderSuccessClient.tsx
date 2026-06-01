"use client";

import { CheckCircle2, Loader2 } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { RequireAuth } from "@/components/auth/RequireAuth";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatPrice } from "@/lib/api";
import { getOrder } from "@/lib/api-client";
import { getOrderStatusLabel } from "@/lib/orders";
import type { Order } from "@/types/order";

export function OrderSuccessClient() {
  return (
    <RequireAuth redirectTo="/orders">
      <SuccessContent />
    </RequireAuth>
  );
}

function SuccessContent() {
  const searchParams = useSearchParams();
  const orderId = searchParams.get("orderId");
  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!orderId) {
      setError("缺少订单号");
      setLoading(false);
      return;
    }
    void getOrder(orderId)
      .then(setOrder)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "无法加载订单");
      })
      .finally(() => setLoading(false));
  }, [orderId]);

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center py-16">
        <Loader2 className="size-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="mx-auto max-w-lg flex-1 px-4 py-16 text-center">
        <p className="text-destructive">{error ?? "订单不存在"}</p>
        <Link href="/orders" className="mt-4 inline-block text-primary underline">
          查看我的订单
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto flex max-w-lg flex-1 flex-col justify-center px-4 py-16">
      <Card>
        <CardHeader className="text-center">
          <CheckCircle2 className="mx-auto mb-2 size-12 text-green-600 dark:text-green-400" />
          <CardTitle className="text-2xl text-green-600 dark:text-green-400">
            支付成功
          </CardTitle>
          <CardDescription>
            已从钱包扣款，请确认收货后款项将结算给商家
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <div className="flex justify-between gap-4">
            <span className="shrink-0 text-muted-foreground">订单号</span>
            <span className="break-all text-right font-mono">{order.id}</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="shrink-0 text-muted-foreground">商品</span>
            <span className="text-right">{order.product_name}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">数量</span>
            <span>{order.quantity}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">合计</span>
            <span className="font-semibold">
              {formatPrice(order.total_price, order.currency)}
            </span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-muted-foreground">状态</span>
            <span>{getOrderStatusLabel(order.status)}</span>
          </div>
          <div className="flex flex-col gap-2 pt-4 sm:flex-row">
            <Link href={`/orders/${order.id}`} className="flex-1">
              <Button className="w-full">订单详情 · 确认收货</Button>
            </Link>
            <Link href="/" className="flex-1">
              <Button variant="outline" className="w-full">
                继续购物
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
