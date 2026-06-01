import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";

import { BuyButton } from "@/components/products/BuyButton";
import { formatPrice, getProduct } from "@/lib/api";

interface ProductDetailPageProps {
  params: Promise<{ id: string }>;
}

export default async function ProductDetailPage({
  params,
}: ProductDetailPageProps) {
  const { id } = await params;

  let product;
  try {
    product = await getProduct(id);
  } catch {
    notFound();
  }

  const specEntries = Object.entries(product.specs);

  return (
    <div className="mx-auto max-w-6xl flex-1 px-4 py-8 sm:px-6">
      <Link
        href="/"
        className="mb-6 inline-flex text-sm text-violet-600 hover:underline dark:text-violet-400"
      >
        ← 返回商品列表
      </Link>

      <div className="grid gap-8 lg:grid-cols-2">
        <div className="relative aspect-[4/3] overflow-hidden rounded-xl border border-zinc-200 bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900">
          <Image
            src={product.image_url}
            alt={product.name}
            fill
            className="object-contain p-8"
            priority
            sizes="(max-width: 1024px) 100vw, 50vw"
          />
        </div>

        <div className="flex flex-col gap-4">
          <p className="text-sm font-medium uppercase tracking-wide text-violet-600 dark:text-violet-400">
            {product.brand}
          </p>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-50 sm:text-3xl">
            {product.name}
          </h1>
          <p className="text-3xl font-bold text-zinc-900 dark:text-zinc-50">
            {formatPrice(product.price, product.currency)}
          </p>
          <p className="inline-flex w-fit rounded-full bg-zinc-100 px-3 py-1 text-sm font-medium text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300">
            显存 {product.vram_gb} GB
          </p>
          <p className="leading-relaxed text-zinc-600 dark:text-zinc-400">
            {product.description}
          </p>

          {specEntries.length > 0 && (
            <div className="mt-2 rounded-xl border border-zinc-200 dark:border-zinc-800">
              <h2 className="border-b border-zinc-200 px-4 py-3 text-sm font-semibold dark:border-zinc-800">
                规格参数
              </h2>
              <dl className="divide-y divide-zinc-100 dark:divide-zinc-800">
                {specEntries.map(([key, value]) => (
                  <div
                    key={key}
                    className="flex justify-between gap-4 px-4 py-2 text-sm"
                  >
                    <dt className="text-zinc-500 dark:text-zinc-400">{key}</dt>
                    <dd className="font-medium text-zinc-900 dark:text-zinc-100">
                      {value}
                    </dd>
                  </div>
                ))}
              </dl>
            </div>
          )}

          <BuyButton productId={product.id} className="mt-4 w-full sm:w-auto" />
        </div>
      </div>
    </div>
  );
}
