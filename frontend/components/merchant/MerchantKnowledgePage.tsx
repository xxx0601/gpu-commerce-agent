"use client";

import { Loader2, Upload } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { RequireMerchant } from "@/components/merchant/RequireMerchant";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  createKnowledgeCategory,
  deleteKnowledgeCategory,
  deleteKnowledgeDocument,
  fetchKnowledgeCategories,
  fetchKnowledgeDocuments,
  uploadKnowledgeDocument,
} from "@/lib/merchant-api-client";
import {
  DOC_TYPE_LABELS,
  STATUS_LABELS,
  type KnowledgeCategory,
  type KnowledgeDocument,
} from "@/types/knowledge";

export function MerchantKnowledgePage() {
  return (
    <RequireMerchant>
      <KnowledgeContent />
    </RequireMerchant>
  );
}

function KnowledgeContent() {
  const [categories, setCategories] = useState<KnowledgeCategory[]>([]);
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [selectedCategoryId, setSelectedCategoryId] = useState("");
  const [uploading, setUploading] = useState(false);
  const [replaceDocId, setReplaceDocId] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [newCategoryName, setNewCategoryName] = useState("");
  const [newCategoryDesc, setNewCategoryDesc] = useState("");
  const [newCategoryKeywords, setNewCategoryKeywords] = useState("");
  const [creatingCategory, setCreatingCategory] = useState(false);
  const [deletingCategoryId, setDeletingCategoryId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cats, docs] = await Promise.all([
        fetchKnowledgeCategories(),
        fetchKnowledgeDocuments(),
      ]);
      setCategories(cats);
      setDocuments(docs);
      setSelectedCategoryId((prev) => prev || cats[0]?.id || "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshDocuments = useCallback(async () => {
    try {
      const [cats, docs] = await Promise.all([
        fetchKnowledgeCategories(),
        fetchKnowledgeDocuments(),
      ]);
      setCategories(cats);
      setDocuments(docs);
    } catch {
      // 轮询时静默失败
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const hasParsing = documents.some((doc) => doc.status === "parsing");
    if (!hasParsing) return;
    const timer = setInterval(() => {
      void refreshDocuments();
    }, 2000);
    return () => clearInterval(timer);
  }, [documents, refreshDocuments]);

  async function handleUpload(file: File) {
    if (!selectedCategoryId) {
      setError("请先选择分类");
      return;
    }
    setUploading(true);
    setError(null);
    setMessage(null);
    try {
      const res = await uploadKnowledgeDocument(
        selectedCategoryId,
        file,
        replaceDocId ?? undefined,
      );
      setMessage(res.message);
      setReplaceDocId(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await refreshDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(doc: KnowledgeDocument) {
    if (!confirm(`确定删除「${doc.filename}」？删除后 AI 将无法检索该文档。`)) {
      return;
    }
    setError(null);
    setMessage(null);
    try {
      const msg = await deleteKnowledgeDocument(doc.id);
      setMessage(msg);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除失败");
    }
  }

  async function handleCreateCategory(e: React.FormEvent) {
    e.preventDefault();
    if (!newCategoryName.trim()) return;
    setCreatingCategory(true);
    setError(null);
    try {
      const cat = await createKnowledgeCategory({
        name: newCategoryName.trim(),
        description: newCategoryDesc.trim() || undefined,
        keywords: newCategoryKeywords.trim() || undefined,
      });
      setNewCategoryName("");
      setNewCategoryDesc("");
      setNewCategoryKeywords("");
      setSelectedCategoryId(cat.id);
      await load();
      setMessage(`已创建分类「${cat.name}」`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建分类失败");
    } finally {
      setCreatingCategory(false);
    }
  }

  async function handleDeleteCategory(cat: KnowledgeCategory) {
    const docCount = documents.filter((d) => d.category_id === cat.id).length;
    const hint =
      docCount > 0
        ? `该分类下有 ${docCount} 个文档，删除后文档与索引将一并移除。`
        : "";
    if (!confirm(`确定删除分类「${cat.name}」？${hint ? `\n${hint}` : ""}`)) {
      return;
    }
    setDeletingCategoryId(cat.id);
    setError(null);
    setMessage(null);
    try {
      const msg = await deleteKnowledgeCategory(cat.id);
      setMessage(msg);
      if (selectedCategoryId === cat.id) {
        setSelectedCategoryId("");
      }
      await refreshDocuments();
      const cats = await fetchKnowledgeCategories();
      setCategories(cats);
      setSelectedCategoryId((prev) => prev || cats[0]?.id || "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "删除分类失败");
    } finally {
      setDeletingCategoryId(null);
    }
  }

  return (
    <div className="mx-auto max-w-5xl flex-1 px-4 py-8 sm:px-6">
      <Link
        href="/merchant"
        className="mb-6 inline-flex text-sm text-primary hover:underline"
      >
        ← 返回概览
      </Link>
      <h1 className="mb-2 text-2xl font-bold">知识库管理</h1>
      <p className="mb-6 text-sm text-muted-foreground">
        上传 .txt、.docx 或 .pdf 文档，AI 客服将按分类标签检索。建议维护售前跑分、保修政策、物流说明、故障排查四类文档。
      </p>

      {error && <p className="mb-4 text-sm text-destructive">{error}</p>}
      {message && (
        <p className="mb-4 text-sm text-green-600 dark:text-green-400">{message}</p>
      )}

      <div className="mb-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">上传文档</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="kb-category">所属分类</Label>
              <select
                id="kb-category"
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm"
                value={selectedCategoryId}
                onChange={(e) => setSelectedCategoryId(e.target.value)}
              >
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                    {cat.is_builtin ? "（推荐）" : ""}
                  </option>
                ))}
              </select>
            </div>
            {replaceDocId && (
              <p className="text-xs text-amber-700 dark:text-amber-400">
                正在更新文档，选择新文件后将覆盖原内容。
                <button
                  type="button"
                  className="ml-2 underline"
                  onClick={() => setReplaceDocId(null)}
                >
                  取消
                </button>
              </p>
            )}
            <Button
              type="button"
              disabled={uploading || !selectedCategoryId}
              onClick={() => fileInputRef.current?.click()}
            >
              {uploading ? (
                <>
                  <Loader2 className="mr-2 size-4 animate-spin" />
                  上传中…
                </>
              ) : (
                <>
                  <Upload className="mr-2 size-4" />
                  {replaceDocId ? "选择文件并更新" : "选择文件上传"}
                </>
              )}
            </Button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,.docx,.pdf"
              className="hidden"
              disabled={uploading}
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) void handleUpload(file);
              }}
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">新建分类</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleCreateCategory(e)} className="space-y-3">
              <div className="space-y-2">
                <Label htmlFor="cat-name">分类名称</Label>
                <Input
                  id="cat-name"
                  value={newCategoryName}
                  onChange={(e) => setNewCategoryName(e.target.value)}
                  placeholder="例如：促销活动说明"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cat-desc">说明（可选）</Label>
                <Input
                  id="cat-desc"
                  value={newCategoryDesc}
                  onChange={(e) => setNewCategoryDesc(e.target.value)}
                  placeholder="该分类文档的用途"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cat-keywords">触发词（可选）</Label>
                <Input
                  id="cat-keywords"
                  value={newCategoryKeywords}
                  onChange={(e) => setNewCategoryKeywords(e.target.value)}
                  placeholder="会员,积分,福利（逗号分隔，用户提到即检索本分类）"
                />
              </div>
              <Button type="submit" variant="outline" disabled={creatingCategory}>
                {creatingCategory ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  "创建分类"
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">文档列表</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <Loader2 className="size-6 animate-spin text-muted-foreground" />
          ) : documents.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              暂无文档，请从上方上传。后端已内置示例模板，路径：
              <code className="mx-1 rounded bg-muted px-1">backend/app/data/knowledge_samples/</code>
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-sm">
                <thead>
                  <tr className="border-b text-muted-foreground">
                    <th className="pb-2 pr-3 font-medium">文件名</th>
                    <th className="pb-2 pr-3 font-medium">所属分类</th>
                    <th className="pb-2 pr-3 font-medium">标签</th>
                    <th className="pb-2 pr-3 font-medium">上传时间</th>
                    <th className="pb-2 pr-3 font-medium">状态</th>
                    <th className="pb-2 font-medium">操作</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.map((doc) => (
                    <tr key={doc.id} className="border-b last:border-0">
                      <td className="py-3 pr-3 font-medium">{doc.filename}</td>
                      <td className="py-3 pr-3">{doc.category_name}</td>
                      <td className="py-3 pr-3">
                        <code className="rounded bg-muted px-1.5 py-0.5 text-xs">
                          {DOC_TYPE_LABELS[doc.doc_type] ?? doc.doc_type}
                        </code>
                      </td>
                      <td className="py-3 pr-3 text-muted-foreground">
                        {new Date(doc.uploaded_at).toLocaleString("zh-CN")}
                      </td>
                      <td className="py-3 pr-3">
                        <StatusBadge status={doc.status} error={doc.error_message} />
                      </td>
                      <td className="py-3">
                        <div className="flex flex-wrap gap-2">
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => {
                              setReplaceDocId(doc.id);
                              setSelectedCategoryId(doc.category_id);
                              fileInputRef.current?.click();
                            }}
                          >
                            更新
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            className="text-destructive"
                            onClick={() => void handleDelete(doc)}
                          >
                            删除
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="mt-6">
        <CardHeader>
          <CardTitle className="text-base">推荐分类与 Agent 标签</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm text-muted-foreground">
          {categories.map((cat) => (
            <div
              key={cat.id}
              className="flex flex-wrap items-center justify-between gap-2 border-b pb-3 last:border-0 last:pb-0"
            >
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium text-foreground">{cat.name}</span>
                {cat.is_builtin && (
                  <Badge variant="secondary" className="text-xs">
                    内置
                  </Badge>
                )}
                <Badge variant="outline">type: {cat.doc_type}</Badge>
                {cat.keywords && (
                  <span className="text-xs">
                    触发词：{cat.keywords}
                  </span>
                )}
                {cat.description && <span>— {cat.description}</span>}
              </div>
              {!cat.is_builtin && (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="text-destructive"
                  disabled={deletingCategoryId === cat.id}
                  onClick={() => void handleDeleteCategory(cat)}
                >
                  {deletingCategoryId === cat.id ? (
                    <Loader2 className="size-4 animate-spin" />
                  ) : (
                    "删除分类"
                  )}
                </Button>
              )}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

function StatusBadge({
  status,
  error,
}: {
  status: KnowledgeDocument["status"];
  error?: string | null;
}) {
  const variant =
    status === "active"
      ? "secondary"
      : status === "failed"
        ? "destructive"
        : "outline";
  return (
    <span title={error ?? undefined}>
      <Badge variant={variant}>{STATUS_LABELS[status]}</Badge>
    </span>
  );
}
