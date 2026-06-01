import type { ChatPaymentAction } from "@/types/chat";

/** 用户可见的聊天模式：智能（自动编排）/ 退款（专用） */
export type ChatMode = "smart" | "refund";

export interface RecommendProductItem {
  id: string;
  name: string;
  price: number;
  brand: string;
}

export interface RecommendFormPayload {
  budget: string;
  purpose: string;
  brand: string;
  motherboard: string;
}

export interface RecommendResponse {
  message: string;
  products: RecommendProductItem[];
}

export interface RefundRequest {
  order_id: string;
  customer_username: string;
  reason: string;
  session_id?: string;
}

export interface RefundResponse {
  message: string;
  escalated_to_human?: boolean;
  agent_blocked?: boolean;
}

export interface OrchestrateResponse {
  message: string;
  intent: string;
  payment_action?: ChatPaymentAction | null;
}

export interface AddressSurchargePayResponse {
  message: string;
  balance: number;
  order_id: string;
}
