export interface ChatMessage {
  role: "user" | "assistant" | "system";
  content: string;
}

export interface ChatResponse {
  message: string;
}

export interface ChatPaymentAction {
  type: "address_surcharge";
  order_id: string;
  amount: number;
  reason?: string | null;
}

export interface ChatSessionMeta {
  session_id: string;
  address_change_status?: string | null;
  address_change_order_id?: string | null;
  pending_address_payment?: ChatPaymentAction | null;
}
