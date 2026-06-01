"use client";

import Link from "next/link";
import { Loader2, MessageCircle, Search, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { RequireMerchant } from "@/components/merchant/RequireMerchant";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { formatPrice } from "@/lib/api";
import {
  contactBuyerForOrder,
  fetchMerchantOrder,
  fetchMerchantOrders,
  refundMerchantOrder,
  shipMerchantOrder,
  updateMerchantOrderShippingAddress,
} from "@/lib/merchant-api-client";
import { canMerchantRefundOrder, getOrderStatusLabel, getOrderStatusVariant } from "@/lib/orders";
import type { Order } from "@/types/order";

function normalizeSearchQuery(raw: string): string {
  return raw.trim().toLowerCase();
}

function extractOrderIdFromPaste(raw: string): string {
  const trimmed = raw.trim();
  const match = trimmed.match(/ord-[a-f0-9]{8,}/i);
  return match ? match[0].toLowerCase() : normalizeSearchQuery(trimmed);
}

function orderMatchesQuery(order: Order, query: string): boolean {
  if (!query) return true;
  if (order.id.toLowerCase() === query) return true;
  const blob = [
    order.id,
    order.customer_username,
    order.customer_name,
    order.product_name,
    order.tracking_number ?? "",
  ]
    .join(" ")
    .toLowerCase();
  return blob.includes(query);
}

export function MerchantOrdersPage() {
  return (
    <RequireMerchant>
      <OrdersContent />
    </RequireMerchant>
  );
}

function OrdersContent() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchText, setSearchText] = useState("");
  const [fetchedOrder, setFetchedOrder] = useState<Order | null>(null);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const highlightRef = useRef<HTMLDivElement>(null);

  const searchQuery = useMemo(
    () => extractOrderIdFromPaste(searchText),
    [searchText],
  );

  useEffect(() => {
    void fetchMerchantOrders()
      .then(setOrders)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "加载失败"),
      )
      .finally(() => setLoading(false));
  }, []);

  const lookupOrder = useCallback(
    async (query: string) => {
      if (!query) {
        setFetchedOrder(null);
        setSearchError(null);
        return;
      }

      const local = orders.find((o) => o.id.toLowerCase() === query);
      if (local) {
        setFetchedOrder(null);
        setSearchError(null);
        return;
      }

      if (!query.startsWith("ord-") || query.length < 12) {
        setFetchedOrder(null);
        if (query.length >= 3) {
          setSearchError(null);
        }
        return;
      }

      setSearching(true);
      setSearchError(null);
      try {
        const order = await fetchMerchantOrder(query);
        setFetchedOrder(order);
        setOrders((prev) =>
          prev.some((o) => o.id === order.id) ? prev : [order, ...prev],
        );
      } catch {
        setFetchedOrder(null);
        setSearchError("未找到该订单，请检查订单号是否完整");
      } finally {
        setSearching(false);
      }
    },
    [orders],
  );

  useEffect(() => {
    void lookupOrder(searchQuery);
  }, [searchQuery, lookupOrder]);

  const displayedOrders = useMemo(() => {
    if (!searchQuery) return orders;
    const fromList = orders.filter((o) => orderMatchesQuery(o, searchQuery));
    if (
      fetchedOrder &&
      !fromList.some((o) => o.id === fetchedOrder.id) &&
      orderMatchesQuery(fetchedOrder, searchQuery)
    ) {
      return [fetchedOrder, ...fromList];
    }
    return fromList;
  }, [orders, searchQuery, fetchedOrder]);

  useEffect(() => {
    if (!searchQuery || displayedOrders.length === 0) return;
    const timer = setTimeout(() => {
      highlightRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 100);
    return () => clearTimeout(timer);
  }, [searchQuery, displayedOrders.length]);

  const handleShipped = (updated: Order) => {
    setOrders((prev) =>
      prev.map((order) => (order.id === updated.id ? updated : order)),
    );
    if (fetchedOrder?.id === updated.id) {
      setFetchedOrder(updated);
    }
  };

  const handleRefunded = (updated: Order) => {
    setOrders((prev) =>
      prev.map((order) => (order.id === updated.id ? updated : order)),
    );
    if (fetchedOrder?.id === updated.id) {
      setFetchedOrder(updated);
    }
  };

  const handleAddressUpdated = (updated: Order) => {
    setOrders((prev) =>
      prev.map((order) => (order.id === updated.id ? updated : order)),
    );
    if (fetchedOrder?.id === updated.id) {
      setFetchedOrder(updated);
    }
  };

  return (
    <div className="mx-auto max-w-3xl flex-1 px-4 py-8 sm:px-6">
      <h1 className="mb-6 text-2xl font-bold">全部订单</h1>

      <div className="mb-6 space-y-2">
        <Label htmlFor="order-search">查询订单</Label>
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              id="order-search"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              onPaste={(e) => {
                const pasted = e.clipboardData.getData("text");
                const id = extractOrderIdFromPaste(pasted);
                if (id.startsWith("ord-")) {
                  e.preventDefault();
                  setSearchText(id);
                }
              }}
              placeholder="粘贴或输入订单号，如 ord-xxxxxxxxxxxx"
              className="pl-9 font-mono text-sm"
              autoComplete="off"
            />
          </div>
          {searchText && (
            <Button
              type="button"
              variant="outline"
              size="icon"
              aria-label="清除查询"
              onClick={() => {
                setSearchText("");
                setFetchedOrder(null);
                setSearchError(null);
              }}
            >
              <X className="size-4" />
            </Button>
          )}
        </div>
        {searching && (
          <p className="text-xs text-muted-foreground">正在查询订单…</p>
        )}
        {searchError && (
          <p className="text-xs text-destructive">{searchError}</p>
        )}
        {searchQuery && !searching && displayedOrders.length > 0 && (
          <p className="text-xs text-muted-foreground">
            已找到 {displayedOrders.length} 条相关订单
          </p>
        )}
      </div>

      {loading && <p className="text-sm text-muted-foreground">加载中…</p>}
      {error && <p className="text-sm text-destructive">{error}</p>}
      {!loading && searchQuery && displayedOrders.length === 0 && !searching && (
        <p className="text-sm text-muted-foreground">没有匹配的订单</p>
      )}
      <div className="space-y-4">
        {displayedOrders.map((order, index) => (
          <div
            key={order.id}
            ref={index === 0 && searchQuery ? highlightRef : undefined}
          >
            <MerchantOrderCard
              order={order}
              highlighted={searchQuery.length > 0 && index === 0}
              onShipped={handleShipped}
              onRefunded={handleRefunded}
              onAddressUpdated={handleAddressUpdated}
            />
          </div>
        ))}
      </div>
      <Link
        href="/merchant"
        className="mt-6 inline-block text-sm text-primary underline"
      >
        ← 返回概览
      </Link>
    </div>
  );
}

function MerchantOrderCard({
  order,
  highlighted = false,
  onShipped,
  onRefunded,
  onAddressUpdated,
}: {
  order: Order;
  highlighted?: boolean;
  onShipped: (order: Order) => void;
  onRefunded: (order: Order) => void;
  onAddressUpdated: (order: Order) => void;
}) {
  const router = useRouter();
  const [trackingNumber, setTrackingNumber] = useState("");
  const [shipping, setShipping] = useState(false);
  const [shipError, setShipError] = useState<string | null>(null);
  const [contacting, setContacting] = useState(false);
  const [contactError, setContactError] = useState<string | null>(null);
  const [refunding, setRefunding] = useState(false);
  const [refundError, setRefundError] = useState<string | null>(null);
  const [refundSuccess, setRefundSuccess] = useState<string | null>(null);
  const [addressDraft, setAddressDraft] = useState(order.shipping_address ?? "");
  const [updatingAddress, setUpdatingAddress] = useState(false);
  const [addressError, setAddressError] = useState<string | null>(null);
  const [addressSuccess, setAddressSuccess] = useState<string | null>(null);

  useEffect(() => {
    setAddressDraft(order.shipping_address ?? "");
  }, [order.shipping_address]);

  const canShip =
    order.status === "paid" || order.status === "confirmed";
  const canRefund = canMerchantRefundOrder(order.status);
  const canEditAddress =
    order.status === "paid" ||
    order.status === "confirmed" ||
    order.status === "shipped";

  const handleShip = () => {
    const value = trackingNumber.trim();
    if (!value) {
      setShipError("请填写快递单号");
      return;
    }
    setShipping(true);
    setShipError(null);
    void shipMerchantOrder(order.id, value)
      .then(onShipped)
      .catch((err) =>
        setShipError(err instanceof Error ? err.message : "发货失败"),
      )
      .finally(() => setShipping(false));
  };

  const handleContact = () => {
    setContacting(true);
    setContactError(null);
    void contactBuyerForOrder(order.id)
      .then((session) => {
        router.push(`/merchant/chats?session=${session.session_id}`);
      })
      .catch((err) =>
        setContactError(err instanceof Error ? err.message : "无法联系买家"),
      )
      .finally(() => setContacting(false));
  };

  const handleRefund = () => {
    const ok = window.confirm(
      `确认为买家 ${order.customer_name}（${order.customer_username}）退款？\n` +
        `订单 ${order.id}\n` +
        `金额 ${order.total_price.toFixed(2)} ${order.currency}\n\n` +
        "退款将退回买家钱包，此操作不可撤销。",
    );
    if (!ok) return;

    setRefunding(true);
    setRefundError(null);
    setRefundSuccess(null);
    void refundMerchantOrder(order.id)
      .then((res) => {
        onRefunded(res.order);
        setRefundSuccess(res.message);
      })
      .catch((err) =>
        setRefundError(err instanceof Error ? err.message : "退款失败"),
      )
      .finally(() => setRefunding(false));
  };

  const handleUpdateAddress = () => {
    const value = addressDraft.trim();
    if (value.length < 5) {
      setAddressError("请填写完整收货地址");
      return;
    }
    setUpdatingAddress(true);
    setAddressError(null);
    setAddressSuccess(null);
    void updateMerchantOrderShippingAddress(order.id, value)
      .then((updated) => {
        onAddressUpdated(updated);
        setAddressSuccess("收货地址已更新，买家「我的订单」将显示最新地址");
      })
      .catch((err) =>
        setAddressError(err instanceof Error ? err.message : "更新失败"),
      )
      .finally(() => setUpdatingAddress(false));
  };

  return (
    <Card
      className={
        highlighted ? "ring-2 ring-primary ring-offset-2 ring-offset-background" : ""
      }
    >
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-3">
          <CardTitle className="text-base">{order.product_name}</CardTitle>
          <Badge variant={getOrderStatusVariant(order.status)}>
            {getOrderStatusLabel(order.status)}
          </Badge>
        </div>
        <p className="font-mono text-xs text-muted-foreground">{order.id}</p>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p>
          买家：{order.customer_name}（{order.customer_username}）
        </p>
        {order.recipient_phone && <p>电话：{order.recipient_phone}</p>}
        {order.shipping_address && (
          <p className="whitespace-pre-wrap">
            收货地址：{order.shipping_address}
          </p>
        )}
        {order.customer_credit_score != null && (
          <p>
            信誉分：{" "}
            <span
              className={
                order.customer_credit_score < 60
                  ? "font-semibold text-destructive"
                  : "font-semibold"
              }
            >
              {order.customer_credit_score}
            </span>{" "}
            / 100
          </p>
        )}
        <p>
          {formatPrice(order.total_price, order.currency)} · 数量{" "}
          {order.quantity}
        </p>
        {order.tracking_number && (
          <p>
            快递单号：{" "}
            <span className="font-mono font-medium">{order.tracking_number}</span>
          </p>
        )}
        <div className="flex flex-wrap gap-2 border-t pt-3">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={contacting}
            onClick={handleContact}
            className="gap-2"
          >
            {contacting ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <>
                <MessageCircle className="size-4" />
                联系买家
              </>
            )}
          </Button>
          {canRefund && (
            <Button
              type="button"
              size="sm"
              variant="destructive"
              disabled={refunding}
              onClick={handleRefund}
            >
              {refunding ? (
                <Loader2 className="size-4 animate-spin" />
              ) : (
                "帮买家退款"
              )}
            </Button>
          )}
        </div>
        {contactError && (
          <p className="text-xs text-destructive">{contactError}</p>
        )}
        {refundError && (
          <p className="text-xs text-destructive">{refundError}</p>
        )}
        {refundSuccess && (
          <p className="text-xs text-green-600 dark:text-green-400">
            {refundSuccess}
          </p>
        )}
        {canEditAddress && (
          <div className="space-y-2 border-t pt-3">
            <p className="text-xs font-medium text-muted-foreground">
              更新收货地址（买家改址申请可在此确认）
            </p>
            <p className="text-xs text-muted-foreground">
              运输中改址请写完整一行：省市区 + 门牌 + 姓名 + 电话
            </p>
            <Textarea
              value={addressDraft}
              onChange={(e) => setAddressDraft(e.target.value)}
              rows={3}
              disabled={updatingAddress}
              placeholder="示例：广东省深圳市南山区科技园南路 1 号，张三，13800138000"
              className="min-h-0 resize-none text-sm"
            />
            <Button
              type="button"
              size="sm"
              variant="secondary"
              disabled={updatingAddress}
              onClick={handleUpdateAddress}
            >
              {updatingAddress ? (
                <Loader2 className="size-4 animate-spin" />
              ) : (
                "确认更新收货地址"
              )}
            </Button>
            {addressError && (
              <p className="text-xs text-destructive">{addressError}</p>
            )}
            {addressSuccess && (
              <p className="text-xs text-green-600 dark:text-green-400">
                {addressSuccess}
              </p>
            )}
          </div>
        )}
        {canShip && (
          <div className="space-y-2 border-t pt-3">
            <p className="text-xs text-muted-foreground">
              买家已付款，请填写快递单号后发货
            </p>
            <div className="flex flex-col gap-2 sm:flex-row">
              <Input
                placeholder="快递单号"
                value={trackingNumber}
                onChange={(e) => setTrackingNumber(e.target.value)}
                disabled={shipping}
              />
              <Button
                type="button"
                disabled={shipping}
                onClick={handleShip}
                className="shrink-0"
              >
                {shipping ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  "确认发货"
                )}
              </Button>
            </div>
            {shipError && (
              <p className="text-xs text-destructive">{shipError}</p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
