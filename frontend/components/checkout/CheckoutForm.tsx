"use client";

import { Loader2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { useAuth } from "@/components/auth/AuthProvider";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { formatPrice } from "@/lib/api";
import { createOrder } from "@/lib/api-client";
import type { Product } from "@/types/product";

interface CheckoutFormProps {
  product: Product;
}

export function CheckoutForm({ product }: CheckoutFormProps) {
  const router = useRouter();
  const { user } = useAuth();
  const [quantity, setQuantity] = useState(1);
  const [customerName, setCustomerName] = useState("");
  const [recipientPhone, setRecipientPhone] = useState("");
  const [shippingAddress, setShippingAddress] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setCustomerName(user.display_name);
    }
  }, [user]);

  const total = product.price * quantity;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const order = await createOrder({
        product_id: product.id,
        quantity,
        customer_name: customerName.trim(),
        recipient_phone: recipientPhone.trim(),
        shipping_address: shippingAddress.trim(),
      });
      router.push(`/orders/${order.id}/pay`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "下单失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>填写订单信息</CardTitle>
        {user && (
          <p className="text-sm text-muted-foreground">
            当前账号：{user.username}
          </p>
        )}
      </CardHeader>
      <CardContent>
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
          <div className="rounded-lg bg-muted p-4 text-sm">
            <p className="font-medium">{product.name}</p>
            <p className="mt-1 text-muted-foreground">
              单价 {formatPrice(product.price, product.currency)} × {quantity} ={" "}
              <span className="font-semibold text-foreground">
                {formatPrice(total, product.currency)}
              </span>
            </p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="quantity">数量</Label>
            <Input
              id="quantity"
              type="number"
              min={1}
              max={10}
              value={quantity}
              onChange={(e) => setQuantity(Number(e.target.value))}
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="name">收货人姓名</Label>
            <Input
              id="name"
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              placeholder="收货人姓名"
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="phone">联系电话</Label>
            <Input
              id="phone"
              type="tel"
              value={recipientPhone}
              onChange={(e) => setRecipientPhone(e.target.value)}
              placeholder="11 位手机号"
              minLength={11}
              maxLength={20}
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="address">收货地址</Label>
            <Textarea
              id="address"
              value={shippingAddress}
              onChange={(e) => setShippingAddress(e.target.value)}
              placeholder="示例：广东省深圳市南山区科技园南路 1 号"
              rows={3}
              minLength={5}
              maxLength={500}
              required
            />
          </div>

          {error && <p className="text-sm text-destructive">{error}</p>}

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                提交中…
              </>
            ) : (
              "确认下单"
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
