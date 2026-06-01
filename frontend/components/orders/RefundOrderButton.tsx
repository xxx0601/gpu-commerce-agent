"use client";

import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface RefundOrderButtonProps {
  orderId: string;
  customerUsername: string;
}

/** 打开聊天窗并预填退款信息（通过 URL hash 提示，用户切换到退款 Tab） */
export function RefundOrderButton({
  orderId,
  customerUsername,
}: RefundOrderButtonProps) {
  function handleClick() {
    window.dispatchEvent(
      new CustomEvent("gpu-chat-refund", {
        detail: { orderId, customerUsername },
      }),
    );
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      className={cn(buttonVariants({ variant: "outline", size: "sm" }))}
    >
      申请退款
    </button>
  );
}
