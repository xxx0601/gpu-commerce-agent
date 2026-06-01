import { getServerApiBaseUrl } from "@/lib/api-config";
import type { Product } from "@/types/product";

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${getServerApiBaseUrl()}${path}`, {
    next: { revalidate: 60 },
  });
  if (!res.ok) {
    throw new Error(`API ${path} failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export async function getProducts(): Promise<Product[]> {
  return fetchJson<Product[]>("/api/v1/products");
}

export async function getProduct(id: string): Promise<Product> {
  return fetchJson<Product>(`/api/v1/products/${id}`);
}

export function formatPrice(price: number, currency = "CNY"): string {
  if (currency === "CNY") {
    return `¥${price.toLocaleString("zh-CN")}`;
  }
  return `${currency} ${price.toLocaleString()}`;
}
