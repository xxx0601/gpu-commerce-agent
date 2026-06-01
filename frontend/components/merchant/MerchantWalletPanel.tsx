"use client";

import { Loader2, Wallet } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { RequireMerchant } from "@/components/merchant/RequireMerchant";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  fetchMerchantWallet,
  withdrawMerchantWallet,
  type MerchantWalletInfo,
} from "@/lib/merchant-api-client";

export function MerchantWalletPanel() {
  return (
    <RequireMerchant>
      <WalletContent />
    </RequireMerchant>
  );
}

function WalletContent() {
  const [wallet, setWallet] = useState<MerchantWalletInfo | null>(null);
  const [amount, setAmount] = useState("");
  const [loading, setLoading] = useState(true);
  const [withdrawing, setWithdrawing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setWallet(await fetchMerchantWallet());
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleWithdraw(e: React.FormEvent) {
    e.preventDefault();
    const value = parseFloat(amount);
    if (!value || value <= 0) {
      setError("请输入有效提现金额");
      return;
    }
    setWithdrawing(true);
    setError(null);
    setMessage(null);
    try {
      const res = await withdrawMerchantWallet(value);
      setWallet(res.wallet);
      setMessage(res.message);
      setAmount("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "提现失败");
    } finally {
      setWithdrawing(false);
    }
  }

  return (
    <div className="mx-auto max-w-lg flex-1 px-4 py-8 sm:px-6">
      <Link
        href="/merchant"
        className="mb-6 inline-flex text-sm text-primary hover:underline"
      >
        ← 返回概览
      </Link>
      <h1 className="mb-6 text-2xl font-bold">商家钱包</h1>

      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <Wallet className="size-5" />
            资金概览
          </CardTitle>
          <p className="text-sm text-muted-foreground">
            买家付款后进入冻结金额；确认收货后转入可提现金额。
          </p>
        </CardHeader>
        <CardContent className="space-y-4">
          {loading ? (
            <Loader2 className="size-6 animate-spin text-muted-foreground" />
          ) : wallet ? (
            <>
              <div className="rounded-lg border-2 border-primary/20 bg-primary/5 p-4">
                <p className="text-sm text-muted-foreground">总金额</p>
                <p className="text-3xl font-bold tabular-nums">
                  ¥{wallet.total_balance.toFixed(2)}
                </p>
                <p className="mt-1 text-xs text-muted-foreground">
                  可提现 + 冻结
                </p>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-lg bg-muted p-4">
                  <p className="text-sm text-muted-foreground">可提现金额</p>
                  <p className="text-2xl font-bold tabular-nums text-green-700 dark:text-green-400">
                    ¥{wallet.withdrawable_balance.toFixed(2)}
                  </p>
                </div>
                <div className="rounded-lg bg-muted p-4">
                  <p className="text-sm text-muted-foreground">冻结金额</p>
                  <p className="text-2xl font-bold tabular-nums text-amber-700 dark:text-amber-400">
                    ¥{wallet.frozen_balance.toFixed(2)}
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    待买家确认收货
                  </p>
                </div>
              </div>
            </>
          ) : null}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">提现</CardTitle>
          <p className="text-sm text-muted-foreground">
            模拟提现，仅从可提现金额扣除，无实际打款。
          </p>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleWithdraw(e)} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="withdraw-amount">提现金额（元）</Label>
              <Input
                id="withdraw-amount"
                type="number"
                min={0.01}
                step={0.01}
                max={wallet?.withdrawable_balance}
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder={
                  wallet
                    ? `最多 ¥${wallet.withdrawable_balance.toFixed(2)}`
                    : "0.00"
                }
              />
            </div>
            {wallet && wallet.withdrawable_balance > 0 && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() =>
                  setAmount(wallet.withdrawable_balance.toFixed(2))
                }
              >
                全部提现
              </Button>
            )}
            {error && <p className="text-sm text-destructive">{error}</p>}
            {message && (
              <p className="text-sm text-green-600 dark:text-green-400">
                {message}
              </p>
            )}
            <Button
              type="submit"
              className="w-full"
              disabled={withdrawing || !wallet || wallet.withdrawable_balance <= 0}
            >
              {withdrawing ? (
                <Loader2 className="size-4 animate-spin" />
              ) : (
                "确认提现"
              )}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
