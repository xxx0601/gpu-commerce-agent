import { Suspense } from "react";

import { OrderSuccessClient } from "@/components/orders/OrderSuccessClient";

export default function OrderSuccessPage() {
  return (
    <Suspense
      fallback={
        <div className="flex flex-1 items-center justify-center py-16 text-muted-foreground">
          加载中…
        </div>
      }
    >
      <OrderSuccessClient />
    </Suspense>
  );
}
