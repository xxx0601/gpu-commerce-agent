export const ORDER_STATUS_LABEL: Record<string, string> = {
  pending: "待支付",
  paid: "已支付·待发货",
  confirmed: "已支付·待发货",
  shipped: "已发货·待收货",
  completed: "已完成",
  cancelled: "已取消",
  refunded: "已退款",
};

export function canMerchantRefundOrder(status: string): boolean {
  return ["paid", "confirmed", "shipped", "completed"].includes(status);
}

export function getOrderStatusLabel(status: string): string {
  return ORDER_STATUS_LABEL[status] ?? status;
}

export type OrderStatusVariant = "default" | "secondary" | "outline" | "destructive";

export function getOrderStatusVariant(status: string): OrderStatusVariant {
  switch (status) {
    case "pending":
      return "outline";
    case "paid":
    case "confirmed":
    case "shipped":
      return "default";
    case "completed":
      return "secondary";
    case "refunded":
      return "destructive";
    case "cancelled":
      return "destructive";
    default:
      return "outline";
  }
}
