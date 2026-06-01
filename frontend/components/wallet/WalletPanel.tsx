"use client";

import { Loader2, Wallet } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { useAuth } from "@/components/auth/AuthProvider";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchWallet, rechargeWallet } from "@/lib/api-client";

const PRESET_AMOUNTS = [100, 500, 1000, 2000, 5000];

export function WalletPanel() {
  const { user, loading: authLoading } = useAuth();
  const [balance, setBalance] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [recharging, setRecharging] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (authLoading || !user) return;
    setLoading(true);
    setError(null);
    try {
      const wallet = await fetchWallet();
      setBalance(wallet.balance);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
      setBalance(null);
    } finally {
      setLoading(false);
    }
  }, [user, authLoading]);

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      setLoading(false);
      setBalance(null);
      setError(null);
      return;
    }
    void load();
  }, [authLoading, user, load]);

  async function handleRecharge(amount: number) {
    setRecharging(amount);
    setError(null);
    setMessage(null);
    try {
      const res = await rechargeWallet(amount);
      setMessage(res.message);
      setBalance(res.balance);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "充值失败");
    } finally {
      setRecharging(null);
    }
  }

  if (!user) {
    return (
      <Card>
        <CardContent className="py-8 text-center text-muted-foreground">
          请先{" "}
          <Link href="/login" className="text-primary underline">
            登录
          </Link>{" "}
          后充值
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Wallet className="size-5" />
          我的钱包
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {loading ? (
          <Loader2 className="size-6 animate-spin text-muted-foreground" />
        ) : error && balance === null ? (
          <div className="space-y-3 rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">
            <p>{error}</p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => void load()}
            >
              重新加载余额
            </Button>
          </div>
        ) : (
          <div className="rounded-lg bg-muted p-4">
            <p className="text-sm text-muted-foreground">账户余额</p>
            <p className="text-3xl font-bold tabular-nums">
              ¥{(balance ?? 0).toFixed(2)}
            </p>
          </div>
        )}

        <div>
          <p className="mb-3 text-sm font-medium">选择充值金额（模拟，无需真实付款）</p>
          <div className="flex flex-wrap gap-2">
            {PRESET_AMOUNTS.map((amount) => (
              <Button
                key={amount}
                variant="outline"
                disabled={recharging !== null}
                onClick={() => void handleRecharge(amount)}
              >
                {recharging === amount ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  `¥${amount}`
                )}
              </Button>
            ))}
          </div>
        </div>

        {message && (
          <p className="text-sm text-green-600 dark:text-green-400">{message}</p>
        )}
        {error && <p className="text-sm text-destructive">{error}</p>}
      </CardContent>
    </Card>
  );
}
