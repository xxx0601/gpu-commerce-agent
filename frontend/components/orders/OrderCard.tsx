import Link from "next/link";

import { ConfirmReceiptButton } from "@/components/orders/ConfirmReceiptButton";
import { RefundOrderButton } from "@/components/orders/RefundOrderButton";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatPrice } from "@/lib/api";
import { getOrderStatusLabel, getOrderStatusVariant } from "@/lib/orders";
import type { Order } from "@/types/order";

export interface OrderListItem {
  id: string;
  product_name: string;
  quantity: number;
  total_price: number;
  currency: string;
  status: string;
  created_at: string;
  customer_name: string;
  customer_username: string;
  recipient_phone?: string | null;
  shipping_address?: string | null;
  tracking_number?: string | null;
}

interface OrderCardProps {
  order: OrderListItem;
  onOrderUpdated?: (order: OrderListItem) => void;
}

function toListItem(order: Order): OrderListItem {
  return {
    id: order.id,
    product_name: order.product_name,
    quantity: order.quantity,
    total_price: order.total_price,
    currency: order.currency,
    status: order.status,
    created_at: order.created_at,
    customer_name: order.customer_name,
    customer_username: order.customer_username,
    recipient_phone: order.recipient_phone,
    shipping_address: order.shipping_address,
    tracking_number: order.tracking_number,
  };
}

export function OrderCard({ order, onOrderUpdated }: OrderCardProps) {
  const statusLabel = getOrderStatusLabel(order.status);
  const statusVariant = getOrderStatusVariant(order.status);

  return (
    <Card>
      <CardHeader className="space-y-3 pb-2">
        <div className="flex items-start justify-between gap-3">
          <CardTitle className="min-w-0 flex-1 text-base leading-snug font-semibold">
            <Link href={`/orders/${order.id}`} className="hover:underline">
              {order.product_name}
            </Link>
          </CardTitle>
          <Badge variant={statusVariant} className="shrink-0">
            {statusLabel}
          </Badge>
        </div>
        <p className="font-mono text-xs text-muted-foreground">{order.id}</p>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
          <span className="text-muted-foreground">
            {order.customer_name} · 数量 {order.quantity}
          </span>
          <span className="font-semibold tabular-nums">
            {formatPrice(order.total_price, order.currency)}
          </span>
        </div>
        {order.tracking_number && (
          <p className="text-muted-foreground">
            快递单号：{" "}
            <span className="font-mono text-foreground">
              {order.tracking_number}
            </span>
          </p>
        )}
        {order.shipping_address && (
          <p className="line-clamp-2 text-muted-foreground">
            收货地址：{" "}
            <span className="text-foreground">{order.shipping_address}</span>
          </p>
        )}
        <div className="flex flex-wrap gap-2">
          {order.status === "pending" && (
            <Link
              href={`/orders/${order.id}/pay`}
              className={cn(buttonVariants({ size: "sm" }))}
            >
              去支付
            </Link>
          )}
          {order.status === "shipped" && (
            <ConfirmReceiptButton
              orderId={order.id}
              onConfirmed={(updated) => onOrderUpdated?.(toListItem(updated))}
            />
          )}
          {(order.status === "paid" ||
            order.status === "confirmed" ||
            order.status === "shipped" ||
            order.status === "completed") && (
            <RefundOrderButton
              orderId={order.id}
              customerUsername={order.customer_username}
            />
          )}
        </div>
      </CardContent>
    </Card>
  );
}
