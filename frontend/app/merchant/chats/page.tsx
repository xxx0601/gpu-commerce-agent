import { Suspense } from "react";

import { MerchantChatsPage } from "@/components/merchant/MerchantChatsPage";

export default function MerchantChatsRoute() {
  return (
    <Suspense fallback={<p className="p-8 text-sm text-muted-foreground">加载中…</p>}>
      <MerchantChatsPage />
    </Suspense>
  );
}
