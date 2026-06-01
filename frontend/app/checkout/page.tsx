import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Suspense } from "react";

import { CheckoutGate } from "@/components/checkout/CheckoutGate";
import { Badge } from "@/components/ui/badge";
import { getProduct } from "@/lib/api";

interface CheckoutPageProps {
  searchParams: Promise<{ productId?: string }>;
}

export default async function CheckoutPage({ searchParams }: CheckoutPageProps) {
  const { productId } = await searchParams;
  if (!productId) notFound();

  let product;
  try {
    product = await getProduct(productId);
  } catch {
    notFound();
  }

  return (
    <div className="mx-auto max-w-3xl flex-1 px-4 py-8 sm:px-6">
      <Link
        href={`/products/${product.id}`}
        className="mb-6 inline-flex text-sm text-primary hover:underline"
      >
        ← 返回商品详情
      </Link>

      <h1 className="mb-6 text-2xl font-bold">确认订单</h1>

      <div className="mb-8 flex gap-4 rounded-xl border bg-card p-4">
        <div className="relative h-24 w-32 shrink-0 overflow-hidden rounded-lg bg-muted">
          <Image
            src={product.image_url}
            alt={product.name}
            fill
            className="object-contain p-2"
          />
        </div>
        <div>
          <Badge variant="secondary" className="mb-1">
            {product.brand}
          </Badge>
          <p className="font-semibold">{product.name}</p>
          <p className="text-sm text-muted-foreground">
            显存 {product.vram_gb} GB
          </p>
        </div>
      </div>

      <Suspense fallback={<p className="text-muted-foreground">加载中…</p>}>
        <CheckoutGate product={product} />
      </Suspense>
    </div>
  );
}
