export type OrderStatus =
  | "pending"
  | "paid"
  | "shipped"
  | "completed"
  | "confirmed"
  | "cancelled"
  | "refunded";

export interface Order {
  id: string;
  user_id?: string | null;
  product_id: string;
  product_name: string;
  quantity: number;
  unit_price: number;
  total_price: number;
  currency: string;
  customer_name: string;
  customer_username: string;
  recipient_phone?: string | null;
  shipping_address?: string | null;
  status: OrderStatus;
  tracking_number?: string | null;
  shipped_at?: string | null;
  customer_credit_score?: number | null;
  created_at: string;
}

export interface OrderCreate {
  product_id: string;
  quantity: number;
  customer_name?: string;
  recipient_phone: string;
  shipping_address: string;
}
