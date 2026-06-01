"use client";

import { Loader2 } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { confirmOrderReceipt } from "@/lib/api-client";
import type { Order } from "@/types/order";

interface ConfirmReceiptButtonProps {
  orderId: string;
  size?: "default" | "sm" | "lg" | "icon";
  onConfirmed?: (order: Order) => void;
}

export function ConfirmReceiptButton({
  orderId,
  size = "sm",
  onConfirmed,
}: ConfirmReceiptButtonProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  return (
    <div className="inline-flex flex-col items-start gap-1">
      <Button
        type="button"
        size={size}
        disabled={loading}
        onClick={() => {
          setLoading(true);
          setError(null);
          void confirmOrderReceipt(orderId)
            .then((order) => onConfirmed?.(order))
            .catch((err) =>
              setError(err instanceof Error ? err.message : "确认失败"),
            )
            .finally(() => setLoading(false));
        }}
      >
        {loading ? <Loader2 className="size-4 animate-spin" /> : "确认收货"}
      </Button>
      {error && <span className="text-xs text-destructive">{error}</span>}
    </div>
  );
}
