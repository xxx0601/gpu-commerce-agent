import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface BuyButtonProps {
  productId: string;
  className?: string;
}

export function BuyButton({ productId, className }: BuyButtonProps) {
  return (
    <Link
      href={`/checkout?productId=${encodeURIComponent(productId)}`}
      className={cn(buttonVariants({ size: "lg" }), className)}
    >
      立即购买
    </Link>
  );
}
