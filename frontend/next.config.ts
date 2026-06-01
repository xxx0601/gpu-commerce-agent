import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  /** 浏览器走同源 /api，由 Next 转发到后端，避免 CORS / 局域网 IP 导致登录、钱包失败 */
  async rewrites() {
    const backend =
      process.env.API_INTERNAL_URL ??
      process.env.NEXT_PUBLIC_API_URL ??
      "http://127.0.0.1:8000";
    const base = backend.replace(/\/$/, "");
    return [
      {
        source: "/api/:path*",
        destination: `${base}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
