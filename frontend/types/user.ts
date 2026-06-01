export type UserRole = "customer" | "merchant";

export interface User {
  id: string;
  username: string;
  display_name: string;
  role: UserRole;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}
