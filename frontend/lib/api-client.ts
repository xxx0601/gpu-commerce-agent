import { clearAuth, getToken } from "@/lib/auth-storage";
import { getClientApiBaseUrl } from "@/lib/api-config";
import type {
  AddressSurchargePayResponse,
  OrchestrateResponse,
  RecommendFormPayload,
  RecommendResponse,
  RefundRequest,
  RefundResponse,
} from "@/types/agent";
import type { AuthResponse } from "@/types/user";
import type { ChatMessage, ChatResponse } from "@/types/chat";
import type { ChatPaymentAction } from "@/types/chat";
import type { Order, OrderCreate } from "@/types/order";
import type { User } from "@/types/user";
import type { WalletInfo } from "@/types/wallet";

function authHeaders(): HeadersInit {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function parseError(res: Response): Promise<string> {
  const err = await res.json().catch(() => ({}));
  if (typeof err.detail === "string") return err.detail;
  if (Array.isArray(err.detail)) {
    const parts = err.detail
      .map((item: { msg?: string }) => item.msg)
      .filter(Boolean);
    if (parts.length > 0) return parts.join("；");
  }
  return `Request failed (${res.status})`;
}

async function request<T>(
  path: string,
  options: RequestInit & { auth?: boolean } = {},
): Promise<T> {
  const { auth = false, ...init } = options;
  const hasBody = init.body != null && init.body !== "";
  const headers: HeadersInit = {
    ...(init.headers as Record<string, string>),
    ...(auth ? authHeaders() : {}),
    ...(hasBody ? { "Content-Type": "application/json" } : {}),
  };
  let res: Response;
  try {
    res = await fetch(`${getClientApiBaseUrl()}${path}`, {
      cache: "no-store",
      ...init,
      headers,
    });
  } catch {
    throw new Error(
      "无法连接后端 API。请确认后端已启动（cd backend → uvicorn --port 8000），保存代码后重启前端 npm run dev，再刷新页面",
    );
  }
  if (res.status === 401 && auth) {
    clearAuth();
    throw new Error("未登录或登录已过期，请重新登录");
  }
  if (!res.ok) {
    const msg = await parseError(res);
    if (res.status >= 500) {
      throw new Error(`服务器错误：${msg}。请确认后端已启动且数据库迁移完成。`);
    }
    throw new Error(msg);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

async function postJson<T>(
  path: string,
  body: unknown,
  auth = false,
): Promise<T> {
  return request<T>(path, {
    method: "POST",
    body: JSON.stringify(body),
    auth,
  });
}

export async function registerUser(
  username: string,
  password: string,
  confirmPassword: string,
  displayName?: string,
): Promise<AuthResponse> {
  return postJson<AuthResponse>("/api/v1/auth/register", {
    username,
    password,
    confirm_password: confirmPassword,
    display_name: displayName || null,
  });
}

export interface ForgotPasswordResponse {
  message: string;
  reset_token?: string | null;
}

export async function requestPasswordReset(
  username: string,
): Promise<ForgotPasswordResponse> {
  return postJson<ForgotPasswordResponse>("/api/v1/auth/forgot-password", {
    username,
  });
}

export async function resetPassword(
  username: string,
  token: string,
  newPassword: string,
  confirmPassword: string,
): Promise<{ message: string }> {
  return postJson<{ message: string }>("/api/v1/auth/reset-password", {
    username,
    token,
    new_password: newPassword,
    confirm_password: confirmPassword,
  });
}

export async function changePassword(
  currentPassword: string,
  newPassword: string,
  confirmPassword: string,
): Promise<{ message: string }> {
  return postJson<{ message: string }>(
    "/api/v1/auth/change-password",
    {
      current_password: currentPassword,
      new_password: newPassword,
      confirm_password: confirmPassword,
    },
    true,
  );
}

export async function loginUser(
  username: string,
  password: string,
): Promise<AuthResponse> {
  return postJson<AuthResponse>("/api/v1/auth/login", { username, password });
}

export async function fetchCurrentUser(): Promise<User> {
  return request<User>("/api/v1/auth/me", { auth: true });
}

export async function sendChat(messages: ChatMessage[]): Promise<string> {
  const data = await postJson<ChatResponse>("/api/v1/chat", { messages });
  return data.message;
}

export async function sendOrchestrate(
  message: string,
  orderId?: string,
  customerUsername?: string,
  sessionId?: string,
): Promise<OrchestrateResponse> {
  return postJson<OrchestrateResponse>(
    "/api/v1/agents/orchestrate",
    {
      message,
      order_id: orderId || null,
      customer_username: customerUsername || null,
      session_id: sessionId || null,
    },
    true,
  );
}

export async function sendRecommend(message: string): Promise<string> {
  const data = await postJson<RecommendResponse>("/api/v1/agents/recommend", {
    message,
  });
  return data.message;
}

export async function sendRecommendForm(
  payload: RecommendFormPayload,
): Promise<RecommendResponse> {
  return postJson<RecommendResponse>("/api/v1/agents/recommend", payload);
}

export async function sendRefund(payload: RefundRequest): Promise<RefundResponse> {
  return postJson<RefundResponse>("/api/v1/agents/refund", payload);
}

export async function createOrder(payload: OrderCreate): Promise<Order> {
  return postJson<Order>("/api/v1/orders", payload, true);
}

export async function getOrders(): Promise<Order[]> {
  return request<Order[]>("/api/v1/orders", { auth: true });
}

export async function getOrder(id: string): Promise<Order> {
  return request<Order>(`/api/v1/orders/${id}`, { auth: true });
}

export async function payOrder(orderId: string): Promise<Order> {
  return postJson<Order>(`/api/v1/orders/${orderId}/pay`, {}, true);
}

export async function confirmOrderReceipt(orderId: string): Promise<Order> {
  return postJson<Order>(
    `/api/v1/orders/${orderId}/confirm-receipt`,
    {},
    true,
  );
}

export async function fetchWallet(): Promise<WalletInfo> {
  return request<WalletInfo>("/api/v1/wallet/me", { method: "GET", auth: true });
}

export async function rechargeWallet(amount: number): Promise<{
  balance: number;
  message: string;
}> {
  return postJson<{ balance: number; message: string }>(
    "/api/v1/wallet/recharge",
    { amount },
    true,
  );
}

export interface ChatHistoryMessage {
  role: "user" | "assistant" | "merchant";
  content: string;
  action?: ChatPaymentAction | null;
}

export async function fetchChatSessionMeta(
  sessionId: string,
): Promise<import("@/types/chat").ChatSessionMeta | null> {
  try {
    return await request<import("@/types/chat").ChatSessionMeta>(
      `/api/v1/chat/history/${encodeURIComponent(sessionId)}/meta`,
      { auth: true },
    );
  } catch {
    return null;
  }
}

export async function payAddressSurcharge(
  orderId: string,
  sessionId: string,
): Promise<AddressSurchargePayResponse> {
  return postJson<AddressSurchargePayResponse>(
    `/api/v1/orders/${orderId}/address-surcharge/pay`,
    { session_id: sessionId },
    true,
  );
}

export async function loadChatHistory(
  sessionId: string,
): Promise<ChatHistoryMessage[]> {
  const res = await fetch(`${getClientApiBaseUrl()}/api/v1/chat/history/${sessionId}`, {
    cache: "no-store",
    headers: authHeaders(),
  });
  if (res.status === 401 || res.status === 403) return [];
  if (!res.ok) return [];
  const data = (await res.json()) as { messages: ChatHistoryMessage[] };
  return data.messages ?? [];
}

export async function saveChatHistory(
  sessionId: string,
  messages: ChatHistoryMessage[],
): Promise<void> {
  await request(`/api/v1/chat/history/${sessionId}`, {
    method: "PUT",
    body: JSON.stringify({ messages }),
    auth: true,
  });
}
