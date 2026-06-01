import Link from "next/link";

export default function ProductNotFound() {
  return (
    <div className="mx-auto flex max-w-lg flex-1 flex-col items-center justify-center gap-4 px-4 py-16 text-center">
      <h1 className="text-xl font-semibold">商品不存在</h1>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        该显卡可能已下架或链接有误。
      </p>
      <Link
        href="/"
        className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white hover:bg-violet-700"
      >
        返回首页
      </Link>
    </div>
  );
}
