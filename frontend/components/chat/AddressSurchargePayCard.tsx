"use client";

import { CreditCard, Loader2, Wallet, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchWallet, payAddressSurcharge, rechargeWallet } from "@/lib/api-client";
import type { ChatPaymentAction } from "@/types/chat";

interface AddressSurchargePayCardProps {
  action: ChatPaymentAction;
  sessionId: string;
  onPaid: (message: string) => void;
  compact?: boolean;
}

export function AddressSurchargePayCard({
  action,
  sessionId,
  onPaid,
  compact = false,
}: AddressSurchargePayCardProps) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [balance, setBalance] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [recharging, setRecharging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!dialogOpen) return;
    void fetchWallet()
      .then((w) => setBalance(w.balance))
      .catch(() => setBalance(null));
  }, [dialogOpen]);

  const insufficient = balance !== null && balance < action.amount;

  async function handlePay() {
    setLoading(true);
    setError(null);
    try {
      const res = await payAddressSurcharge(action.order_id, sessionId);
      setDialogOpen(false);
      onPaid(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "支付失败");
    } finally {
      setLoading(false);
    }
  }

  async function quickRecharge() {
    const need = Math.max(action.amount - (balance ?? 0), 50);
    setRecharging(true);
    setError(null);
    try {
      const res = await rechargeWallet(need);
      setBalance(res.balance);
    } catch (err) {
      setError(err instanceof Error ? err.message : "充值失败");
    } finally {
      setRecharging(false);
    }
  }

  return (
    <>
      <div
        className={
          compact
            ? "mt-2 rounded-lg border border-amber-300 bg-amber-50 p-2 dark:border-amber-800 dark:bg-amber-950"
            : "mt-2 rounded-xl border border-amber-300 bg-amber-50 p-3 dark:border-amber-800 dark:bg-amber-950"
        }
      >
        <p className="text-xs font-medium text-amber-900 dark:text-amber-100">
          改址补运费 ¥{action.amount.toFixed(2)}
        </p>
        {action.reason && (
          <p className="mt-1 text-xs text-amber-800 dark:text-amber-200">
            {action.reason}
          </p>
        )}
        <Button
          type="button"
          size="sm"
          className="mt-2 w-full"
          onClick={() => setDialogOpen(true)}
        >
          <CreditCard className="mr-1 size-3.5" />
          立即补运费 / 转账
        </Button>
      </div>

      {dialogOpen && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center bg-black/50 p-4"
          role="dialog"
          aria-modal="true"
          aria-label="改址补运费"
        >
          <Card className="relative w-full max-w-md">
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="absolute right-2 top-2"
              onClick={() => setDialogOpen(false)}
              aria-label="关闭"
            >
              <X className="size-4" />
            </Button>
            <CardHeader>
              <CardTitle className="text-base">改址补运费</CardTitle>
              <p className="text-sm text-muted-foreground">
                订单 {action.order_id} · 支付后自动完成改址
              </p>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="rounded-lg bg-muted p-3 text-sm">
                <p className="text-2xl font-bold">¥{action.amount.toFixed(2)}</p>
                {action.reason && (
                  <p className="mt-2 text-muted-foreground">{action.reason}</p>
                )}
                {balance !== null && (
                  <p className="mt-2 text-muted-foreground">
                    当前余额：¥{balance.toFixed(2)}
                  </p>
                )}
              </div>
              {insufficient && (
                <p className="text-sm text-destructive">
                  余额不足，可快捷充值或前往{" "}
                  <Link href="/wallet" className="underline">
                    钱包
                  </Link>
                </p>
              )}
              {error && <p className="text-sm text-destructive">{error}</p>}
              {insufficient && (
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  disabled={recharging}
                  onClick={() => void quickRecharge()}
                >
                  {recharging ? (
                    <Loader2 className="size-4 animate-spin" />
                  ) : (
                    <>
                      <Wallet className="mr-1 size-4" />
                      快捷充值
                    </>
                  )}
                </Button>
              )}
              <Button
                type="button"
                className="w-full"
                disabled={loading || insufficient}
                onClick={() => void handlePay()}
              >
                {loading ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  "确认支付并完成改址"
                )}
              </Button>
            </CardContent>
          </Card>
        </div>
      )}
    </>
  );
}
