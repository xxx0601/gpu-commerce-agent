"use client";

import { CreditCard, Loader2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatPrice } from "@/lib/api";
import { fetchWallet, payOrder } from "@/lib/api-client";
import { cn } from "@/lib/utils";
import type { Order } from "@/types/order";

interface PayOrderFormProps {
  order: Order;
}

function isPaidStatus(status: string) {
  return status === "paid" || status === "confirmed";
}

export function PayOrderForm({ order }: PayOrderFormProps) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [balance, setBalance] = useState<number | null>(null);

  useEffect(() => {
    void fetchWallet()
      .then((w) => setBalance(w.balance))
      .catch(() => setBalance(null));
  }, []);

  async function handlePay() {
    setLoading(true);
    setError(null);
    try {
      const paid = await payOrder(order.id);
      router.push(`/orders/success?orderId=${paid.id}`);
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "支付失败");
    } finally {
      setLoading(false);
    }
  }

  if (isPaidStatus(order.status) || order.status === "completed") {
    return (
      <Card>
        <CardContent className="py-8 text-center">
          <p className="text-muted-foreground">该订单已支付</p>
          <Link
            href={`/orders/${order.id}`}
            className={cn(buttonVariants(), "mt-4 inline-flex")}
          >
            查看订单 · 确认收货
          </Link>
        </CardContent>
      </Card>
    );
  }

  if (order.status !== "pending") {
    return (
      <Card>
        <CardContent className="py-8 text-center text-muted-foreground">
          当前订单状态无法支付（{order.status}）
        </CardContent>
      </Card>
    );
  }

  const insufficient =
    balance !== null && balance < order.total_price;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <CreditCard className="size-5" />
          余额支付
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="rounded-lg bg-muted p-4 text-sm">
          <p className="font-medium">{order.product_name}</p>
          <p className="mt-2 text-2xl font-bold">
            {formatPrice(order.total_price, order.currency)}
          </p>
          {(order.recipient_phone || order.shipping_address) && (
            <div className="mt-3 space-y-1 border-t border-border/60 pt-3 text-muted-foreground">
              <p>收货人：{order.customer_name}</p>
              {order.recipient_phone && <p>电话：{order.recipient_phone}</p>}
              {order.shipping_address && (
                <p className="whitespace-pre-wrap">地址：{order.shipping_address}</p>
              )}
            </div>
          )}
          {balance !== null && (
            <p className="mt-2 text-muted-foreground">
              当前余额：¥{balance.toFixed(2)}
            </p>
          )}
        </div>
        {insufficient && (
          <p className="text-sm text-destructive">
            余额不足，请先{" "}
            <Link href="/wallet" className="underline">
              充值
            </Link>
          </p>
        )}
        {error && <p className="text-sm text-destructive">{error}</p>}
        <Button
          className="w-full"
          size="lg"
          disabled={loading || insufficient}
          onClick={() => void handlePay()}
        >
          {loading ? (
            <>
              <Loader2 className="size-4 animate-spin" />
              支付处理中…
            </>
          ) : (
            "确认支付"
          )}
        </Button>
      </CardContent>
    </Card>
  );
}
