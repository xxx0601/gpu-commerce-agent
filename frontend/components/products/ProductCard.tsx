import Image from "next/image";
import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { formatPrice } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { Product } from "@/types/product";

interface ProductCardProps {
  product: Product;
}

export function ProductCard({ product }: ProductCardProps) {
  return (
    <article className="flex flex-col overflow-hidden rounded-xl border bg-card shadow-sm transition hover:border-primary/40 hover:shadow-md">
      <div className="relative aspect-[4/3] bg-zinc-100 dark:bg-zinc-800">
        <Image
          src={product.image_url}
          alt={product.name}
          fill
          className="object-cover p-4"
          sizes="(max-width: 768px) 100vw, 33vw"
        />
      </div>
      <div className="flex flex-1 flex-col gap-3 p-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-violet-600 dark:text-violet-400">
            {product.brand}
          </p>
          <h2 className="mt-1 line-clamp-2 text-base font-semibold text-zinc-900 dark:text-zinc-50">
            {product.name}
          </h2>
        </div>
        <div className="flex items-end justify-between gap-2">
          <div>
            <p className="text-lg font-bold text-zinc-900 dark:text-zinc-50">
              {formatPrice(product.price, product.currency)}
            </p>
            <p className="text-sm text-zinc-500 dark:text-zinc-400">
              显存 {product.vram_gb} GB
            </p>
          </div>
        </div>
        <Link
          href={`/products/${product.id}`}
          className={cn(buttonVariants(), "mt-auto w-full")}
        >
          查看详情
        </Link>
      </div>
    </article>
  );
}
