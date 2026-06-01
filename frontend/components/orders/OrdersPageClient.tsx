"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { RequireAuth } from "@/components/auth/RequireAuth";
import { OrderCard, type OrderListItem } from "@/components/orders/OrderCard";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { getOrders } from "@/lib/api-client";
import { cn } from "@/lib/utils";

export function OrdersPageClient() {
  return (
    <RequireAuth redirectTo="/orders">
      <OrdersContent />
    </RequireAuth>
  );
}

function OrdersContent() {
  const [orders, setOrders] = useState<OrderListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadOrders = useCallback(() => {
    return getOrders()
      .then((data) =>
        setOrders(
          data.map((o) => ({
            id: o.id,
            product_name: o.product_name,
            quantity: o.quantity,
            total_price: o.total_price,
            currency: o.currency,
            status: o.status,
            created_at: o.created_at,
            customer_name: o.customer_name,
            customer_username: o.customer_username,
            recipient_phone: o.recipient_phone,
            shipping_address: o.shipping_address,
            tracking_number: o.tracking_number,
          })),
        ),
      )
      .catch((err) => {
        setError(err instanceof Error ? err.message : "无法加载订单");
      });
  }, []);

  useEffect(() => {
    setLoading(true);
    void loadOrders().finally(() => setLoading(false));
  }, [loadOrders]);

  useEffect(() => {
    function onVisible() {
      if (document.visibilityState === "visible") {
        void loadOrders();
      }
    }
    window.addEventListener("focus", onVisible);
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.removeEventListener("focus", onVisible);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [loadOrders]);

  return (
    <div className="mx-auto max-w-3xl flex-1 px-4 py-8 sm:px-6">
      <div className="mb-6 flex items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">我的订单</h1>
        <Link
          href="/"
          className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
        >
          返回商城
        </Link>
      </div>

      {loading && (
        <p className="text-sm text-muted-foreground">加载中…</p>
      )}

      {error && (
        <p className="rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
        </p>
      )}

      {!loading && !error && orders.length === 0 && (
        <Card>
          <CardContent className="py-12 text-center text-muted-foreground">
            暂无订单，去{" "}
            <Link href="/" className="text-primary underline">
              选购显卡
            </Link>
          </CardContent>
        </Card>
      )}

      <div className="space-y-4">
        {orders.map((order) => (
          <OrderCard
            key={order.id}
            order={order}
            onOrderUpdated={(updated) =>
              setOrders((prev) =>
                prev.map((item) => (item.id === updated.id ? updated : item)),
              )
            }
          />
        ))}
      </div>
    </div>
  );
}
