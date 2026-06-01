"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { RequireAuth } from "@/components/auth/RequireAuth";
import { PayOrderForm } from "@/components/orders/PayOrderForm";
import { getOrder } from "@/lib/api-client";
import type { Order } from "@/types/order";

interface PayOrderPageClientProps {
  orderId: string;
}

export function PayOrderPageClient({ orderId }: PayOrderPageClientProps) {
  return (
    <RequireAuth redirectTo={`/orders/${orderId}/pay`}>
      <PayOrderContent orderId={orderId} />
    </RequireAuth>
  );
}

function PayOrderContent({ orderId }: PayOrderPageClientProps) {
  const router = useRouter();
  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getOrder(orderId)
      .then((o) => {
        if (
          o.status === "paid" ||
          o.status === "confirmed" ||
          o.status === "completed"
        ) {
          router.replace(`/orders/${o.id}`);
          return;
        }
        setOrder(o);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "订单不存在");
      })
      .finally(() => setLoading(false));
  }, [orderId, router]);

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
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-lg flex-1 px-4 py-8 sm:px-6">
      <Link
        href="/orders"
        className="mb-6 inline-flex text-sm text-primary hover:underline"
      >
        ← 返回我的订单
      </Link>
      <h1 className="mb-6 text-2xl font-bold">支付订单</h1>
      <PayOrderForm order={order} />
    </div>
  );
}
