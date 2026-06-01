export type KnowledgeDocStatus = "parsing" | "active" | "failed";

export interface KnowledgeCategory {
  id: string;
  name: string;
  doc_type: string;
  description?: string | null;
  keywords?: string | null;
  is_builtin: boolean;
  created_at: string;
}

export interface KnowledgeDocument {
  id: string;
  category_id: string;
  category_name: string;
  doc_type: string;
  filename: string;
  status: KnowledgeDocStatus;
  chunk_count: number;
  error_message?: string | null;
  uploaded_at: string;
  updated_at: string;
}

export const DOC_TYPE_LABELS: Record<string, string> = {
  benchmarks: "售前推荐",
  warranty: "保修售后",
  logistics: "发货物流",
  tech_support: "故障排查",
  promotion: "优惠活动",
};

export const STATUS_LABELS: Record<KnowledgeDocStatus, string> = {
  parsing: "解析中",
  active: "已生效",
  failed: "解析失败",
};
