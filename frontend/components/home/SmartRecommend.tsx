"use client";

import { Loader2, X } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { sendRecommendForm } from "@/lib/api-client";
import { formatPrice } from "@/lib/api";
import type { RecommendProductItem } from "@/types/agent";

export function SmartRecommendHero() {
  const [open, setOpen] = useState(false);
  const [budget, setBudget] = useState("");
  const [purpose, setPurpose] = useState("");
  const [brand, setBrand] = useState("");
  const [motherboard, setMotherboard] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [products, setProducts] = useState<RecommendProductItem[]>([]);
  const [submitted, setSubmitted] = useState(false);

  function resetForm() {
    setBudget("");
    setPurpose("");
    setBrand("");
    setMotherboard("");
    setError(null);
    setMessage(null);
    setProducts([]);
    setSubmitted(false);
  }

  function closeDialog() {
    setOpen(false);
    resetForm();
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!budget.trim() || !purpose.trim()) {
      setError("请填写预算和用途");
      return;
    }
    setLoading(true);
    setError(null);
    setMessage(null);
    setProducts([]);
    try {
      const res = await sendRecommendForm({
        budget: budget.trim(),
        purpose: purpose.trim(),
        brand: brand.trim() || "不限",
        motherboard: motherboard.trim() || "未填写",
      });
      setMessage(res.message);
      setProducts(res.products);
      setSubmitted(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "推荐失败，请稍后重试");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <p className="mt-2 text-zinc-600 dark:text-zinc-400">
        AI 驱动的显卡选购平台 — 浏览热门 GPU，智能推荐→
        <button
          type="button"
          className="font-bold text-primary underline-offset-2 hover:underline"
          onClick={() => {
            resetForm();
            setOpen(true);
          }}
        >
          【点击这里】
        </button>
      </p>

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="recommend-dialog-title"
        >
          <div className="relative max-h-[90vh] w-full max-w-md overflow-y-auto rounded-xl border bg-background p-6 shadow-lg">
            <button
              type="button"
              className="absolute right-3 top-3 rounded-md p-1 text-muted-foreground hover:bg-muted"
              onClick={closeDialog}
              aria-label="关闭"
            >
              <X className="size-4" />
            </button>

            {!submitted ? (
              <>
                <h2
                  id="recommend-dialog-title"
                  className="mb-4 text-lg font-semibold"
                >
                  智能显卡推荐
                </h2>
                <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="rec-budget">您的预算：</Label>
                    <Input
                      id="rec-budget"
                      placeholder="例如：5000 元、8000 左右"
                      value={budget}
                      onChange={(e) => setBudget(e.target.value)}
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="rec-purpose">您的用途：</Label>
                    <Input
                      id="rec-purpose"
                      placeholder="例如：3A 游戏、AI 推理、视频剪辑"
                      value={purpose}
                      onChange={(e) => setPurpose(e.target.value)}
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="rec-brand">您偏好的品牌：</Label>
                    <Input
                      id="rec-brand"
                      placeholder="例如：NVIDIA、AMD，或填「不限」"
                      value={brand}
                      onChange={(e) => setBrand(e.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="rec-motherboard">您的主板型号：</Label>
                    <Input
                      id="rec-motherboard"
                      placeholder="例如：华硕 B460M、微星 H510M（用于匹配 PCIe 插槽空间）"
                      value={motherboard}
                      onChange={(e) => setMotherboard(e.target.value)}
                    />
                    <p className="text-xs text-muted-foreground">
                      若需加装网卡等扩展卡，请如实填写；B460 等小板建议避开三槽厚重显卡。
                    </p>
                  </div>
                  {error && (
                    <p className="text-sm text-destructive">{error}</p>
                  )}
                  <Button type="submit" className="w-full" disabled={loading}>
                    {loading ? (
                      <>
                        <Loader2 className="size-4 animate-spin" />
                        AI 分析中…
                      </>
                    ) : (
                      "确认并获取推荐"
                    )}
                  </Button>
                </form>
              </>
            ) : (
              <div className="space-y-4 pr-6">
                <h2 className="text-lg font-semibold">推荐结果</h2>
                {loading ? (
                  <Loader2 className="size-6 animate-spin text-muted-foreground" />
                ) : (
                  <>
                    {message && (
                      <div className="whitespace-pre-wrap rounded-lg bg-muted p-3 text-sm leading-relaxed">
                        {message}
                      </div>
                    )}
                    {products.length > 0 && (
                      <div className="space-y-2">
                        <p className="text-sm font-medium">推荐商品</p>
                        <ul className="space-y-2">
                          {products.map((p) => (
                            <li key={p.id}>
                              <Link
                                href={`/products/${p.id}`}
                                className="flex items-center justify-between rounded-lg border px-3 py-2 text-sm transition-colors hover:border-primary hover:bg-primary/5"
                                onClick={closeDialog}
                              >
                                <span>
                                  <span className="font-medium">{p.name}</span>
                                  <span className="ml-2 text-muted-foreground">
                                    {p.brand}
                                  </span>
                                </span>
                                <span className="font-semibold text-primary">
                                  {formatPrice(p.price)}
                                </span>
                              </Link>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {error && (
                      <p className="text-sm text-destructive">{error}</p>
                    )}
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        className="flex-1"
                        onClick={() => {
                          setSubmitted(false);
                          setMessage(null);
                          setProducts([]);
                        }}
                      >
                        重新填写
                      </Button>
                      <Button
                        type="button"
                        className="flex-1"
                        onClick={closeDialog}
                      >
                        关闭
                      </Button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}
