/** 服务端组件 / SSR 请求（Docker 内可用 backend 主机名） */
export function getServerApiBaseUrl(): string {
  const url =
    process.env.API_INTERNAL_URL ??
    process.env.NEXT_PUBLIC_API_URL ??
    "http://localhost:8000";
  return url.replace(/\/$/, "");
}

/** 浏览器端 JSON 请求：走同源 /api，由 next.config rewrites 转发到后端 */
export function getClientApiBaseUrl(): string {
  if (typeof window !== "undefined") {
    return "";
  }
  const url = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  return url.replace(/\/$/, "");
}

/**
 * 浏览器端文件上传：直连后端，绕过 Next.js rewrite（multipart 经代理易卡住）。
 */
export function getDirectApiBaseUrl(): string {
  const url =
    process.env.NEXT_PUBLIC_API_URL ??
    (typeof window !== "undefined"
      ? `${window.location.protocol}//${window.location.hostname}:8000`
      : "http://127.0.0.1:8000");
  return url.replace(/\/$/, "");
}
