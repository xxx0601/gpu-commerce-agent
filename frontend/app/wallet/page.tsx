import Link from "next/link";

import { WalletPanel } from "@/components/wallet/WalletPanel";

export default function WalletPage() {
  return (
    <div className="mx-auto max-w-lg flex-1 px-4 py-8 sm:px-6">
      <Link
        href="/"
        className="mb-6 inline-flex text-sm text-primary hover:underline"
      >
        ← 返回商城
      </Link>
      <h1 className="mb-6 text-2xl font-bold">充值中心</h1>
      <WalletPanel />
    </div>
  );
}
