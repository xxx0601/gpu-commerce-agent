"use client";

import { Loader2, MessageCircle, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

import { useAuth } from "@/components/auth/AuthProvider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  fetchChatSessionMeta,
  loadChatHistory,
  saveChatHistory,
  sendOrchestrate,
  sendRefund,
} from "@/lib/api-client";
import { AddressSurchargePayCard } from "@/components/chat/AddressSurchargePayCard";
import { getChatSessionIdForUser, clearGuestChatSession } from "@/lib/chat-session";
import { cn } from "@/lib/utils";
import type { ChatMode } from "@/types/agent";
import type { ChatPaymentAction } from "@/types/chat";

interface UiMessage {
  id: string;
  role: "user" | "assistant" | "merchant";
  content: string;
  action?: ChatPaymentAction | null;
}

const WELCOME_BY_MODE: Record<ChatMode, string> = {
  smart:
    "你好！我是 GPU 商城智能助手。可以问我显卡推荐、商品规格、发货物流、装机问题等，我会根据你的问题自动处理。",
  refund:
    "你好！我是退款助手。请填写下方订单号与下单账号，并说明退款原因。输入「转人工」可立即转接商家客服。",
};

const MODE_LABELS: Record<ChatMode, string> = {
  smart: "智能",
  refund: "退款",
};

const VISIBLE_MODES: ChatMode[] = ["smart", "refund"];

function welcomeMessage(mode: ChatMode): UiMessage {
  return {
    id: `welcome-${mode}`,
    role: "assistant",
    content: WELCOME_BY_MODE[mode],
  };
}

export function ChatWidget() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<ChatMode>("smart");
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<UiMessage[]>([
    welcomeMessage("smart"),
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [orderId, setOrderId] = useState("");
  const [refundUsername, setRefundUsername] = useState("");
  const [pendingPayment, setPendingPayment] = useState<ChatPaymentAction | null>(
    null,
  );
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const sessionIdRef = useRef("");

  function chatSessionId() {
    const id = getChatSessionIdForUser(user?.id);
    sessionIdRef.current = id;
    return id;
  }

  const loadHistoryForUser = useCallback(
    async (userId: string | null | undefined, currentMode: ChatMode) => {
      const sessionId = getChatSessionIdForUser(userId);
      sessionIdRef.current = sessionId;
      setMessages([welcomeMessage(currentMode)]);
      setInput("");
      setError(null);

      try {
        const history = await loadChatHistory(sessionId);
        if (history.length > 0) {
          setMessages([
            welcomeMessage(currentMode),
            ...history.map((m, i) => ({
              id: `hist-${i}`,
              role: m.role as UiMessage["role"],
              content: m.content,
              action: m.action ?? undefined,
            })),
          ]);
        }
      } catch {
        /* ignore */
      }
    },
    [],
  );

  useEffect(() => {
    function onLogout() {
      clearGuestChatSession();
    }
    window.addEventListener("gpu-auth-logout", onLogout);
    return () => window.removeEventListener("gpu-auth-logout", onLogout);
  }, []);

  useEffect(() => {
    void loadHistoryForUser(user?.id, mode);
  }, [user?.id, mode, loadHistoryForUser]);

  useEffect(() => {
    if (!open) return;
    void loadHistoryForUser(user?.id, mode);
  }, [open, user?.id, mode, loadHistoryForUser]);

  async function refreshSessionMeta() {
    if (!user?.id) {
      setPendingPayment(null);
      return;
    }
    const meta = await fetchChatSessionMeta(chatSessionId());
    setPendingPayment(meta?.pending_address_payment ?? null);
  }

  useEffect(() => {
    if (!open || !user?.id) return;
    void refreshSessionMeta();
    const timer = setInterval(() => void refreshSessionMeta(), 5000);
    return () => clearInterval(timer);
  }, [open, user?.id]);

  async function persistChat(msgs: UiMessage[]) {
    const payload = msgs
      .filter((m) => !m.id.startsWith("welcome"))
      .map((m) => ({
        role: m.role as "user" | "assistant" | "merchant",
        content: m.content,
        action: m.action ?? null,
      }));
    try {
      await saveChatHistory(chatSessionId(), payload);
    } catch {
      /* 历史记录保存失败不影响聊天 */
    }
  }

  useEffect(() => {
    if (!open) return;
    const sessionId = getChatSessionIdForUser(user?.id);
    const timer = setInterval(() => {
      void loadChatHistory(sessionId)
        .then((history) => {
          if (history.length === 0) return;
          setMessages((prev) => {
            const welcome = prev.find((m) => m.id.startsWith("welcome"));
            const nonWelcome = prev.filter((m) => !m.id.startsWith("welcome"));
            const merged = history.map((m, i) => ({
              id: `hist-${i}`,
              role: m.role as UiMessage["role"],
              content: m.content,
              action: m.action ?? undefined,
            }));
            if (
              nonWelcome.length === merged.length &&
              nonWelcome.every(
                (m, i) =>
                  m.content === merged[i]?.content &&
                  m.role === merged[i]?.role &&
                  JSON.stringify(m.action) === JSON.stringify(merged[i]?.action),
              )
            ) {
              return prev;
            }
            return welcome ? [welcome, ...merged] : merged;
          });
        })
        .catch(() => {
          /* ignore */
        });
    }, 5000);
    return () => clearInterval(timer);
  }, [open, user?.id, mode]);

  useEffect(() => {
    const container = messagesContainerRef.current;
    if (!container) return;
    container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
  }, [messages, loading, open]);

  const switchMode = useCallback((next: ChatMode) => {
    setMode(next);
  }, []);

  useEffect(() => {
    function onRefundPrefill(event: Event) {
      const detail = (event as CustomEvent<{ orderId: string; customerUsername: string }>)
        .detail;
      setOpen(true);
      setMode("refund");
      setMessages([welcomeMessage("refund")]);
      setOrderId(detail.orderId);
      setRefundUsername(detail.customerUsername);
      setError(null);
    }
    window.addEventListener("gpu-chat-refund", onRefundPrefill);
    return () => window.removeEventListener("gpu-chat-refund", onRefundPrefill);
  }, []);

  async function handleSend() {
    const text = input.trim();
    if (!text || loading) return;

    if (mode === "refund" && (!orderId.trim() || !refundUsername.trim())) {
      setError("请先填写订单号和下单账号");
      return;
    }

    const userMsg: UiMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: text,
    };
    const nextMessages = [...messages, userMsg];
    setMessages(nextMessages);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      let reply: string;
      let paymentAction: ChatPaymentAction | null = null;
      if (mode === "smart") {
        const result = await sendOrchestrate(text, undefined, undefined, chatSessionId());
        reply = result.message;
        paymentAction = result.payment_action ?? null;
      } else {
        const result = await sendRefund({
          order_id: orderId.trim(),
          customer_username: refundUsername.trim(),
          reason: text,
          session_id: chatSessionId(),
        });
        reply = result.message;
      }
      setMessages((prev) => {
        const next = [
          ...prev,
          {
            id: `a-${Date.now()}`,
            role: "assistant" as const,
            content: reply,
            action: paymentAction ?? undefined,
          },
        ];
        void persistChat(next);
        if (paymentAction) setPendingPayment(paymentAction);
        else void refreshSessionMeta();
        return next;
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "发送失败，请稍后重试";
      setError(msg);
      setMessages((prev) => {
        const next = [
          ...prev,
          {
            id: `err-${Date.now()}`,
            role: "assistant" as const,
            content: `抱歉，请求失败：${msg}`,
          },
        ];
        void persistChat(next);
        return next;
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      {open && (
        <div
          className="fixed bottom-24 right-4 z-50 flex h-[min(560px,75vh)] w-[min(420px,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border bg-card shadow-2xl"
          role="dialog"
          aria-label="AI 助手"
        >
          <div className="flex items-center justify-between border-b bg-primary px-4 py-3 text-primary-foreground">
            <div>
              <p className="font-semibold">AI 助手</p>
              <p className="text-xs opacity-80">
                {mode === "smart" ? "智能问答 · 自动匹配服务" : "退款与售后"}
              </p>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              onClick={() => setOpen(false)}
              className="text-primary-foreground hover:bg-primary-foreground/20 hover:text-primary-foreground"
              aria-label="关闭"
            >
              <X />
            </Button>
          </div>

          <div className="flex gap-1 border-b p-2">
            {VISIBLE_MODES.map((m) => (
              <Button
                key={m}
                type="button"
                size="sm"
                variant={mode === m ? "default" : "outline"}
                className="flex-1 text-sm"
                onClick={() => switchMode(m)}
              >
                {MODE_LABELS[m]}
              </Button>
            ))}
          </div>

          {mode === "refund" && (
            <div className="grid gap-2 border-b p-3 sm:grid-cols-2">
              <div className="space-y-1">
                <Label htmlFor="refund-order-id" className="text-xs">
                  订单号
                </Label>
                <Input
                  id="refund-order-id"
                  value={orderId}
                  onChange={(e) => setOrderId(e.target.value)}
                  placeholder="ord-xxxxxxxxxxxx"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label htmlFor="refund-username" className="text-xs">
                  下单账号
                </Label>
                <Input
                  id="refund-username"
                  value={refundUsername}
                  onChange={(e) => setRefundUsername(e.target.value)}
                  placeholder="与订单一致"
                  className="h-8 text-xs"
                />
              </div>
            </div>
          )}

          <div
            ref={messagesContainerRef}
            className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto overscroll-contain p-4"
          >
            <div className="space-y-3">
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={cn(
                    "max-w-[90%] rounded-2xl px-3 py-2 text-sm leading-relaxed whitespace-pre-wrap break-words",
                    msg.role === "user"
                      ? "ml-auto bg-primary text-primary-foreground"
                      : msg.role === "merchant"
                        ? "border border-emerald-300 bg-emerald-50 text-emerald-950 dark:border-emerald-800 dark:bg-emerald-950 dark:text-emerald-50"
                        : "bg-muted text-foreground",
                  )}
                >
                  {msg.role === "merchant" && (
                    <p className="mb-1 text-xs opacity-70">商家客服</p>
                  )}
                  {msg.content}
                  {msg.action?.type === "address_surcharge" && user && (
                    <AddressSurchargePayCard
                      action={msg.action}
                      sessionId={chatSessionId()}
                      compact
                      onPaid={(paidMsg) => {
                        setPendingPayment(null);
                        setMessages((prev) => {
                          const next = [
                            ...prev,
                            {
                              id: `pay-${Date.now()}`,
                              role: "assistant" as const,
                              content: paidMsg,
                            },
                          ];
                          void persistChat(next);
                          return next;
                        });
                      }}
                    />
                  )}
                </div>
              ))}
              {loading && (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="size-4 animate-spin" />
                  思考中…
                </div>
              )}
            </div>
          </div>

          {error && (
            <p className="border-t px-3 py-1 text-xs text-destructive">{error}</p>
          )}

          {mode === "smart" && pendingPayment && user && (
            <div className="border-t px-3 py-2">
              <AddressSurchargePayCard
                action={pendingPayment}
                sessionId={chatSessionId()}
                onPaid={(paidMsg) => {
                  setPendingPayment(null);
                  setMessages((prev) => {
                    const next = [
                      ...prev,
                      {
                        id: `pay-${Date.now()}`,
                        role: "assistant" as const,
                        content: paidMsg,
                      },
                    ];
                    void persistChat(next);
                    return next;
                  });
                }}
              />
            </div>
          )}

          <div className="flex gap-2 border-t p-3">
            <Textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void handleSend();
                }
              }}
              placeholder={
                mode === "refund" ? "说明退款原因…" : "描述你的问题…"
              }
              rows={2}
              disabled={loading}
              className="min-h-0 resize-none"
            />
            <Button
              type="button"
              onClick={() => void handleSend()}
              disabled={loading || !input.trim()}
              className="self-end"
            >
              发送
            </Button>
          </div>
        </div>
      )}

      <Button
        type="button"
        size="icon-lg"
        onClick={() => setOpen((v) => !v)}
        className="fixed bottom-6 right-6 z-50 size-14 rounded-full shadow-lg"
        aria-label={open ? "关闭 AI 助手" : "打开 AI 助手"}
      >
        {open ? <X className="size-6" /> : <MessageCircle className="size-6" />}
      </Button>
    </>
  );
}
