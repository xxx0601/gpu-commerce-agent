import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";

import { AuthProvider } from "@/components/auth/AuthProvider";
import { ChatWidget } from "@/components/chat/ChatWidget";
import { ConditionalShopChrome } from "@/components/layout/ConditionalShopChrome";
import { Header } from "@/components/layout/Header";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "AI GPU Commerce — 显卡商城",
  description: "AI 驱动的显卡电商与销售自动化平台",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="zh-CN"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col bg-background text-foreground">
        <AuthProvider>
          <ConditionalShopChrome>
            <Header />
          </ConditionalShopChrome>
          <main className="flex flex-1 flex-col">{children}</main>
          <ConditionalShopChrome>
            <ChatWidget />
          </ConditionalShopChrome>
        </AuthProvider>
      </body>
    </html>
  );
}
