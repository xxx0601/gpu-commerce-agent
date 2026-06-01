"use client";

import Link from "next/link";
import { Loader2 } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { RequireMerchant } from "@/components/merchant/RequireMerchant";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import {
  blacklistMerchantUser,
  contactBuyerForOrder,
  fetchMerchantChat,
  fetchMerchantChats,
  sendMerchantChatMessage,
  unblacklistMerchantUser,
  type MerchantChatSession,
} from "@/lib/merchant-api-client";
import type { ChatHistoryMessage } from "@/lib/api-client";

export function MerchantChatsPage() {
  return (
    <RequireMerchant>
      <ChatsContent />
    </RequireMerchant>
  );
}

function messageRoleLabel(role: ChatHistoryMessage["role"]) {
  if (role === "user") return "玩家";
  if (role === "merchant") return "商家";
  return "AI";
}

function ChatsContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const targetSession = searchParams.get("session");
  const targetOrder = searchParams.get("order");

  const [sessions, setSessions] = useState<MerchantChatSession[]>([]);
  const [selected, setSelected] = useState<MerchantChatSession | null>(null);
  const [messages, setMessages] = useState<ChatHistoryMessage[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [reply, setReply] = useState("");
  const [sending, setSending] = useState(false);
  const [deepLinkDone, setDeepLinkDone] = useState(false);

  const loadSessions = useCallback(async () => {
    try {
      const data = await fetchMerchantChats();
      setSessions(data);
      setError(null);
      return data;
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
      return [];
    } finally {
      setLoading(false);
    }
  }, []);

  const openSession = useCallback(async (session: MerchantChatSession) => {
    setSelected(session);
    setActionMsg(null);
    try {
      const data = await fetchMerchantChat(session.session_id);
      setMessages(data.messages);
      setSessions((prev) =>
        prev.map((s) =>
          s.session_id === session.session_id
            ? { ...s, merchant_unread: false }
            : s,
        ),
      );
    } catch (err) {
      setMessages([]);
      setError(err instanceof Error ? err.message : "加载对话失败");
    }
  }, []);

  useEffect(() => {
    void loadSessions();
    const timer = setInterval(() => void loadSessions(), 8000);
    return () => clearInterval(timer);
  }, [loadSessions]);

  useEffect(() => {
    if (deepLinkDone || loading) return;

    async function openDeepLink() {
      if (targetOrder) {
        try {
          const session = await contactBuyerForOrder(targetOrder);
          const list = await loadSessions();
          const found =
            list.find((s) => s.session_id === session.session_id) ?? session;
          await openSession(found);
          router.replace(`/merchant/chats?session=${session.session_id}`);
        } catch (err) {
          setError(err instanceof Error ? err.message : "无法联系该买家");
        } finally {
          setDeepLinkDone(true);
        }
        return;
      }

      if (targetSession) {
        const session = sessions.find((s) => s.session_id === targetSession);
        if (session) {
          void openSession(session);
        }
        setDeepLinkDone(true);
      }
    }

    void openDeepLink();
  }, [
    deepLinkDone,
    loading,
    openSession,
    router,
    sessions,
    targetOrder,
    targetSession,
    loadSessions,
  ]);

  useEffect(() => {
    if (!selected) return;
    const timer = setInterval(() => {
      void fetchMerchantChat(selected.session_id)
        .then((data) => setMessages(data.messages))
        .catch(() => {
          /* 轮询失败静默 */
        });
    }, 5000);
    return () => clearInterval(timer);
  }, [selected]);

  async function toggleBlacklist() {
    if (!selected?.user_id) return;
    setActionMsg(null);
    try {
      const msg = selected.is_blacklisted
        ? await unblacklistMerchantUser(selected.user_id)
        : await blacklistMerchantUser(selected.user_id);
      setActionMsg(msg);
      await loadSessions();
      setSelected((prev) =>
        prev ? { ...prev, is_blacklisted: !prev.is_blacklisted } : prev,
      );
    } catch (err) {
      setActionMsg(err instanceof Error ? err.message : "操作失败");
    }
  }

  async function handleSendReply() {
    if (!selected || !reply.trim() || sending) return;
    setSending(true);
    setActionMsg(null);
    try {
      const data = await sendMerchantChatMessage(
        selected.session_id,
        reply.trim(),
      );
      setMessages(data.messages);
      setReply("");
      await loadSessions();
    } catch (err) {
      setActionMsg(err instanceof Error ? err.message : "发送失败");
    } finally {
      setSending(false);
    }
  }

  const pendingCount = sessions.filter(
    (s) => s.needs_human && s.merchant_unread,
  ).length;

  return (
    <div className="mx-auto max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <div className="mb-6 flex items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">玩家对话 / 客服工单</h1>
        {pendingCount > 0 && (
          <Badge variant="destructive" className="animate-pulse">
            {pendingCount} 条待处理人工工单
          </Badge>
        )}
      </div>
      <p className="mb-4 text-sm text-muted-foreground">
        可从「全部订单」点击「联系买家」直接进入对应该买家的会话；也可在此回复玩家消息。
      </p>
      {loading && <p className="text-sm text-muted-foreground">加载中…</p>}
      {error && <p className="mb-4 text-sm text-destructive">{error}</p>}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-2">
          {sessions.length === 0 && !loading && (
            <p className="text-sm text-muted-foreground">暂无对话记录</p>
          )}
          {sessions.map((s) => (
            <button
              key={s.session_id}
              type="button"
              onClick={() => void openSession(s)}
              className={`w-full rounded-lg border p-3 text-left text-sm transition-colors hover:bg-muted ${
                selected?.session_id === s.session_id
                  ? "border-primary bg-muted"
                  : s.needs_human && s.merchant_unread
                    ? "border-destructive/60 bg-destructive/5"
                    : ""
              }`}
            >
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-medium">
                  {s.display_name || s.username || "未绑定用户"}
                </p>
                {s.needs_human && s.merchant_unread && (
                  <Badge variant="destructive">待人工</Badge>
                )}
                {s.address_change_label && (
                  <Badge variant="secondary" className="text-xs">
                    {s.address_change_label}
                  </Badge>
                )}
                {s.is_blacklisted && (
                  <Badge variant="outline">已拉黑</Badge>
                )}
                {s.credit_score != null && (
                  <Badge variant="outline">信誉 {s.credit_score}</Badge>
                )}
              </div>
              {s.handoff_order_id && (
                <p className="mt-1 text-xs text-muted-foreground">
                  订单：{s.handoff_order_id}
                </p>
              )}
              {s.handoff_reason && (
                <p className="mt-1 line-clamp-2 text-xs text-amber-700 dark:text-amber-400">
                  工单：{s.handoff_reason}
                </p>
              )}
              <p className="mt-1 line-clamp-2 text-muted-foreground">
                {s.last_message || "（无消息）"}
              </p>
            </button>
          ))}
        </div>

        <Card className="flex min-h-[420px] flex-col">
          <CardHeader className="flex flex-row items-start justify-between gap-2">
            <CardTitle className="text-base">
              {selected
                ? `与 ${selected.display_name || selected.username || "买家"} 的对话`
                : "对话内容"}
            </CardTitle>
            {selected?.user_id && (
              <Button
                type="button"
                size="sm"
                variant={selected.is_blacklisted ? "outline" : "destructive"}
                onClick={() => void toggleBlacklist()}
              >
                {selected.is_blacklisted ? "解除拉黑" : "拉黑用户"}
              </Button>
            )}
          </CardHeader>
          <CardContent className="flex min-h-0 flex-1 flex-col gap-3">
            <div className="max-h-[360px] flex-1 space-y-3 overflow-y-auto text-sm">
              {!selected && (
                <p className="text-muted-foreground">请选择左侧会话</p>
              )}
              {selected?.address_change_label && (
                <div className="rounded-md border border-sky-400/60 bg-sky-50 px-3 py-2 text-center text-sm font-semibold tracking-wide text-sky-900 dark:border-sky-700 dark:bg-sky-950 dark:text-sky-100">
                  [{selected.address_change_label}]
                  {selected.address_change_order_id && (
                    <span className="mt-1 block text-xs font-normal text-sky-800 dark:text-sky-300">
                      订单 {selected.address_change_order_id}
                    </span>
                  )}
                </div>
              )}
              {selected?.needs_human && (
                <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-amber-900 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-100">
                  <p className="font-medium">人工客服工单</p>
                  {selected.handoff_reason && (
                    <p className="mt-1 whitespace-pre-wrap">
                      {selected.handoff_reason}
                    </p>
                  )}
                </div>
              )}
              {actionMsg && (
                <p className="text-sm text-green-600 dark:text-green-400">
                  {actionMsg}
                </p>
              )}
              {messages.map((m, i) => (
                <div
                  key={`${selected?.session_id}-${i}`}
                  className={
                    m.role === "user"
                      ? "rounded-lg bg-primary/10 p-2"
                      : m.role === "merchant"
                        ? "rounded-lg border border-emerald-300 bg-emerald-50 p-2 dark:border-emerald-800 dark:bg-emerald-950"
                        : "rounded-lg bg-muted p-2"
                  }
                >
                  <p className="text-xs text-muted-foreground">
                    {messageRoleLabel(m.role)}
                  </p>
                  <p className="whitespace-pre-wrap">{m.content}</p>
                </div>
              ))}
            </div>

            {selected && (
              <div className="flex gap-2 border-t pt-3">
                <Textarea
                  value={reply}
                  onChange={(e) => setReply(e.target.value)}
                  placeholder="输入回复，买家将在小助手中看到…"
                  rows={2}
                  disabled={sending}
                  className="min-h-0 resize-none"
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      void handleSendReply();
                    }
                  }}
                />
                <Button
                  type="button"
                  className="self-end"
                  disabled={sending || !reply.trim()}
                  onClick={() => void handleSendReply()}
                >
                  {sending ? (
                    <Loader2 className="size-4 animate-spin" />
                  ) : (
                    "发送"
                  )}
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Link
        href="/merchant"
        className="mt-6 inline-block text-sm text-primary underline"
      >
        ← 返回概览
      </Link>
    </div>
  );
}
