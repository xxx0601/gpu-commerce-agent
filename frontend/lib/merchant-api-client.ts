import { getClientApiBaseUrl, getDirectApiBaseUrl } from "@/lib/api-config";
import {
  clearMerchantAuth,
  getMerchantToken,
} from "@/lib/merchant-auth-storage";
import type { ChatHistoryMessage } from "@/lib/api-client";
import type { KnowledgeCategory, KnowledgeDocument } from "@/types/knowledge";
import type { Order } from "@/types/order";
import type { AuthResponse, User } from "@/types/user";

export interface MerchantStats {
  total_orders: number;
  pending_orders: number;
  paid_orders: number;
  completed_orders: number;
  total_products: number;
  merchant_balance: number;
  pending_handoffs: number;
  auto_intercept_count: number;
  auto_refund_count: number;
}

export interface MerchantWalletInfo {
  total_balance: number;
  withdrawable_balance: number;
  frozen_balance: number;
}

export interface MerchantChatSession {
  session_id: string;
  user_id: string | null;
  username: string | null;
  display_name: string | null;
  credit_score: number | null;
  message_count: number;
  last_message: string | null;
  updated_at: string | null;
  needs_human: boolean;
  handoff_reason: string | null;
  handoff_order_id: string | null;
  merchant_unread: boolean;
  is_blacklisted: boolean;
  address_change_status?: string | null;
  address_change_order_id?: string | null;
  address_change_label?: string | null;
}

function merchantHeaders(): HeadersInit {
  const token = getMerchantToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function parseError(res: Response): Promise<string> {
  const err = await res.json().catch(() => ({}));
  if (typeof err.detail === "string") return err.detail;
  return `Request failed (${res.status})`;
}

async function merchantRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const hasBody = options.body != null && options.body !== "";
  let res: Response;
  try {
    res = await fetch(`${getClientApiBaseUrl()}${path}`, {
      cache: "no-store",
      ...options,
      headers: {
        ...(options.headers as Record<string, string>),
        ...merchantHeaders(),
        ...(hasBody ? { "Content-Type": "application/json" } : {}),
      },
    });
  } catch {
    throw new Error(
      "无法连接后端。请确认 uvicorn 已启动（端口 8000），并用 http://localhost:3000 打开商家后台",
    );
  }
  if (res.status === 401) {
    clearMerchantAuth();
    throw new Error("商家登录已过期，请重新登录");
  }
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json() as Promise<T>;
}

export async function merchantLogin(
  username: string,
  password: string,
): Promise<AuthResponse> {
  let res: Response;
  try {
    res = await fetch(`${getClientApiBaseUrl()}/api/v1/merchant/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
  } catch {
    throw new Error(
      "无法连接后端。请确认后端已启动（端口 8000），并刷新本页后重试",
    );
  }
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json() as Promise<AuthResponse>;
}

export async function fetchMerchantMe(): Promise<User> {
  return merchantRequest<User>("/api/v1/merchant/me");
}

export async function fetchMerchantStats(): Promise<MerchantStats> {
  return merchantRequest<MerchantStats>("/api/v1/merchant/stats");
}

export async function fetchMerchantWallet(): Promise<MerchantWalletInfo> {
  return merchantRequest<MerchantWalletInfo>("/api/v1/merchant/wallet");
}

export async function withdrawMerchantWallet(
  amount: number,
): Promise<{ wallet: MerchantWalletInfo; message: string }> {
  return merchantRequest<{ wallet: MerchantWalletInfo; message: string }>(
    "/api/v1/merchant/wallet/withdraw",
    { method: "POST", body: JSON.stringify({ amount }) },
  );
}

export async function fetchMerchantOrders(): Promise<Order[]> {
  return merchantRequest<Order[]>("/api/v1/merchant/orders");
}

export async function fetchMerchantOrder(id: string): Promise<Order> {
  return merchantRequest<Order>(`/api/v1/merchant/orders/${id}`);
}

export async function shipMerchantOrder(
  orderId: string,
  trackingNumber: string,
): Promise<Order> {
  return merchantRequest<Order>(`/api/v1/merchant/orders/${orderId}/ship`, {
    method: "POST",
    body: JSON.stringify({ tracking_number: trackingNumber }),
  });
}

export interface MerchantRefundResult {
  order: Order;
  message: string;
}

export async function updateMerchantOrderShippingAddress(
  orderId: string,
  shippingAddress: string,
): Promise<Order> {
  return merchantRequest<Order>(
    `/api/v1/merchant/orders/${orderId}/shipping-address`,
    {
      method: "PATCH",
      body: JSON.stringify({ shipping_address: shippingAddress }),
    },
  );
}

export async function refundMerchantOrder(
  orderId: string,
): Promise<MerchantRefundResult> {
  return merchantRequest<MerchantRefundResult>(
    `/api/v1/merchant/orders/${orderId}/refund`,
    { method: "POST" },
  );
}

export async function contactBuyerForOrder(
  orderId: string,
): Promise<MerchantChatSession> {
  return merchantRequest<MerchantChatSession>(
    `/api/v1/merchant/orders/${orderId}/contact`,
    { method: "POST" },
  );
}

export async function sendMerchantChatMessage(
  sessionId: string,
  content: string,
): Promise<{ messages: ChatHistoryMessage[] }> {
  return merchantRequest<{ messages: ChatHistoryMessage[] }>(
    `/api/v1/merchant/chats/${sessionId}/messages`,
    { method: "POST", body: JSON.stringify({ content }) },
  );
}

export async function fetchMerchantChats(): Promise<MerchantChatSession[]> {
  return merchantRequest<MerchantChatSession[]>("/api/v1/merchant/chats");
}

export async function fetchMerchantChat(
  sessionId: string,
): Promise<{ messages: ChatHistoryMessage[] }> {
  return merchantRequest<{ messages: ChatHistoryMessage[] }>(
    `/api/v1/merchant/chats/${sessionId}`,
  );
}

export async function blacklistMerchantUser(userId: string): Promise<string> {
  const res = await merchantRequest<{ message: string }>(
    `/api/v1/merchant/users/${userId}/blacklist`,
    { method: "POST" },
  );
  return res.message;
}

export async function unblacklistMerchantUser(userId: string): Promise<string> {
  const res = await merchantRequest<{ message: string }>(
    `/api/v1/merchant/users/${userId}/unblacklist`,
    { method: "POST" },
  );
  return res.message;
}

export async function fetchKnowledgeCategories(): Promise<KnowledgeCategory[]> {
  return merchantRequest<KnowledgeCategory[]>("/api/v1/merchant/knowledge/categories");
}

export async function createKnowledgeCategory(payload: {
  name: string;
  description?: string;
  keywords?: string;
}): Promise<KnowledgeCategory> {
  return merchantRequest<KnowledgeCategory>("/api/v1/merchant/knowledge/categories", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function deleteKnowledgeCategory(categoryId: string): Promise<string> {
  const res = await merchantRequest<{ message: string }>(
    `/api/v1/merchant/knowledge/categories/${categoryId}`,
    { method: "DELETE" },
  );
  return res.message;
}

export async function fetchKnowledgeDocuments(): Promise<KnowledgeDocument[]> {
  return merchantRequest<KnowledgeDocument[]>("/api/v1/merchant/knowledge/documents");
}

export async function uploadKnowledgeDocument(
  categoryId: string,
  file: File,
  replaceDocId?: string,
): Promise<{ document: KnowledgeDocument; message: string }> {
  const form = new FormData();
  form.append("category_id", categoryId);
  form.append("file", file);
  if (replaceDocId) {
    form.append("replace_doc_id", replaceDocId);
  }

  const token = getMerchantToken();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60_000);

  let res: Response;
  try {
    res = await fetch(
      `${getDirectApiBaseUrl()}/api/v1/merchant/knowledge/documents`,
      {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: form,
        cache: "no-store",
        signal: controller.signal,
      },
    );
  } catch (err) {
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("上传超时，请确认后端已启动（端口 8000）后重试");
    }
    throw new Error("无法连接后端，请确认 uvicorn 已启动（端口 8000）");
  } finally {
    clearTimeout(timeout);
  }
  if (res.status === 401) {
    clearMerchantAuth();
    throw new Error("商家登录已过期，请重新登录");
  }
  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return res.json() as Promise<{ document: KnowledgeDocument; message: string }>;
}

export async function deleteKnowledgeDocument(docId: string): Promise<string> {
  const res = await merchantRequest<{ message: string }>(
    `/api/v1/merchant/knowledge/documents/${docId}`,
    { method: "DELETE" },
  );
  return res.message;
}
