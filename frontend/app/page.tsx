import { SmartRecommendHero } from "@/components/home/SmartRecommend";
import { ProductGrid } from "@/components/products/ProductGrid";
import { getProducts } from "@/lib/api";
import type { Product } from "@/types/product";

export default async function HomePage() {
  let products: Product[] = [];
  let error: string | null = null;

  try {
    products = await getProducts();
  } catch {
    error =
      "无法加载商品数据，请确认后端已启动（http://localhost:8000）并已执行 uvicorn。";
  }

  return (
    <div className="mx-auto max-w-6xl flex-1 px-4 py-8 sm:px-6">
      <section className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-50 sm:text-3xl">
          显卡商城
        </h1>
        <SmartRecommendHero />
      </section>

      {error ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-100">
          {error}
        </div>
      ) : (
        <ProductGrid products={products} />
      )}
    </div>
  );
}
