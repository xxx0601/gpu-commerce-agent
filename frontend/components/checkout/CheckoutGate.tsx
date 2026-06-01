"use client";

import { RequireAuth } from "@/components/auth/RequireAuth";
import { CheckoutForm } from "@/components/checkout/CheckoutForm";
import type { Product } from "@/types/product";

interface CheckoutGateProps {
  product: Product;
}

export function CheckoutGate({ product }: CheckoutGateProps) {
  return (
    <RequireAuth redirectTo={`/checkout?productId=${product.id}`}>
      <CheckoutForm product={product} />
    </RequireAuth>
  );
}
