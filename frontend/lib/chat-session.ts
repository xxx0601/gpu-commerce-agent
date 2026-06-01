const GUEST_SESSION_KEY = "gpu-chat-guest-session-id";

/** 登录用户固定会话 ID，与商家侧「联系买家」一致。 */
export function buyerChatSessionId(userId: string): string {
  return `buyer-${userId}`;
}

export function getChatSessionIdForUser(userId?: string | null): string {
  if (typeof window === "undefined") return "ssr-placeholder";

  if (userId) {
    return buyerChatSessionId(userId);
  }

  let id = localStorage.getItem(GUEST_SESSION_KEY);
  if (!id) {
    id = `sess-${crypto.randomUUID().replace(/-/g, "").slice(0, 16)}`;
    localStorage.setItem(GUEST_SESSION_KEY, id);
  }
  return id;
}

/** @deprecated 使用 getChatSessionIdForUser */
export function getOrCreateChatSessionId(userId?: string | null): string {
  return getChatSessionIdForUser(userId);
}

export function clearGuestChatSession(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(GUEST_SESSION_KEY);
}

export function resetChatSessionId(userId?: string | null): string {
  if (userId) {
    return buyerChatSessionId(userId);
  }
  const id = `sess-${crypto.randomUUID().replace(/-/g, "").slice(0, 16)}`;
  localStorage.setItem(GUEST_SESSION_KEY, id);
  return id;
}
