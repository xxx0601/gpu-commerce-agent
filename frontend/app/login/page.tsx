import { Suspense } from "react";

import { LoginForm } from "@/components/auth/LoginForm";

export default function LoginPage() {
  return (
    <div className="flex flex-1 items-center justify-center px-4 py-12">
      <Suspense fallback={<p className="text-muted-foreground">加载中…</p>}>
        <LoginForm />
      </Suspense>
    </div>
  );
}
