"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { RequireAuth } from "@/components/auth/RequireAuth";
import { ConfirmReceiptButton } from "@/components/orders/ConfirmReceiptButton";
import { RefundOrderButton } from "@/components/orders/RefundOrderButton";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatPrice } from "@/lib/api";
import { getOrder } from "@/lib/api-client";
import { getOrderStatusLabel, getOrderStatusVariant } from "@/lib/orders";
import type { Order } from "@/types/order";
import { cn } from "@/lib/utils";

interface OrderDetailClientProps {
  orderId: string;
}

export function OrderDetailClient({ orderId }: OrderDetailClientProps) {
  return (
    <RequireAuth redirectTo={`/orders/${orderId}`}>
      <OrderDetailContent orderId={orderId} />
    </RequireAuth>
  );
}

function OrderDetailContent({ orderId }: OrderDetailClientProps) {
  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const isAwaitingShip =
    order?.status === "paid" || order?.status === "confirmed";
  const isShipped = order?.status === "shipped";

  useEffect(() => {
    setLoading(true);
    void getOrder(orderId)
      .then(setOrder)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "订单不存在");
      })
      .finally(() => setLoading(false));
  }, [orderId]);

  const reloadOrder = useCallback(() => {
    void getOrder(orderId).then(setOrder).catch(() => {});
  }, [orderId]);

  useEffect(() => {
    function onVisible() {
      if (document.visibilityState === "visible") {
        reloadOrder();
      }
    }
    window.addEventListener("focus", onVisible);
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.removeEventListener("focus", onVisible);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [reloadOrder]);

  if (loading) {
    return (
      <div className="mx-auto max-w-lg flex-1 px-4 py-8 sm:px-6">
        <p className="text-sm text-muted-foreground">加载中…</p>
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="mx-auto max-w-lg flex-1 px-4 py-8 sm:px-6">
        <p className="text-sm text-destructive">{error ?? "订单不存在"}</p>
        <Link href="/orders" className="mt-4 inline-block text-sm text-primary underline">
          返回我的订单
        </Link>
      </div>
    );
  }

  const statusLabel = getOrderStatusLabel(order.status);
  const statusVariant = getOrderStatusVariant(order.status);

  return (
    <div className="mx-auto max-w-lg flex-1 px-4 py-8 sm:px-6">
      <Link
        href="/orders"
        className="mb-6 inline-flex text-sm text-primary hover:underline"
      >
        ← 返回我的订单
      </Link>

      <Card>
        <CardHeader>
          <div className="flex items-start justify-between gap-3">
            <CardTitle className="text-lg">订单详情</CardTitle>
            <Badge variant={statusVariant}>{statusLabel}</Badge>
          </div>
          <p className="font-mono text-xs text-muted-foreground">{order.id}</p>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <Row label="商品" value={order.product_name} />
          <Row label="数量" value={String(order.quantity)} />
          <Row
            label="合计"
            value={formatPrice(order.total_price, order.currency)}
            bold
          />
          <Row label="客户" value={order.customer_name} />
          {order.recipient_phone && (
            <Row label="联系电话" value={order.recipient_phone} />
          )}
          {order.shipping_address && (
            <div className="space-y-1">
              <span className="text-muted-foreground">收货地址</span>
              <p className="whitespace-pre-wrap">{order.shipping_address}</p>
            </div>
          )}
          <Row label="账号" value={order.customer_username} />
          <Row
            label="下单时间"
            value={new Date(order.created_at).toLocaleString("zh-CN")}
          />
          {order.tracking_number && (
            <Row label="快递单号" value={order.tracking_number} bold />
          )}
          {isAwaitingShip && (
            <p className="text-xs text-muted-foreground">
              商家尚未发货，请耐心等待。
            </p>
          )}

          <div className="flex flex-wrap gap-2 pt-4">
            {order.status === "pending" && (
              <Link
                href={`/orders/${order.id}/pay`}
                className={cn(buttonVariants())}
              >
                去支付
              </Link>
            )}
            {isShipped && (
              <>
                <ConfirmReceiptButton
                  orderId={order.id}
                  size="default"
                  onConfirmed={setOrder}
                />
                <RefundOrderButton
                  orderId={order.id}
                  customerUsername={order.customer_username}
                />
              </>
            )}
            {isAwaitingShip && (
              <RefundOrderButton
                orderId={order.id}
                customerUsername={order.customer_username}
              />
            )}
            {order.status === "completed" && (
              <RefundOrderButton
                orderId={order.id}
                customerUsername={order.customer_username}
              />
            )}
          </div>
          {isShipped && (
            <p className="text-xs text-muted-foreground">
              确认收货后，款项将结算给商家。
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function Row({
  label,
  value,
  bold,
}: {
  label: string;
  value: string;
  bold?: boolean;
}) {
  return (
    <div className="flex justify-between gap-4">
      <span className="text-muted-foreground">{label}</span>
      <span className={bold ? "font-semibold" : ""}>{value}</span>
    </div>
  );
}
