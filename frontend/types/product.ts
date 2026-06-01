export interface Product {
  id: string;
  name: string;
  brand: string;
  price: number;
  currency: string;
  vram_gb: number;
  image_url: string;
  description: string;
  specs: Record<string, number | string>;
}
