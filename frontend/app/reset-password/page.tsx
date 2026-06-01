import { Suspense } from "react";

import { ResetPasswordForm } from "@/components/auth/ResetPasswordForm";

export default function ResetPasswordPage() {
  return (
    <div className="flex flex-1 items-center justify-center px-4 py-12">
      <Suspense fallback={<p className="text-muted-foreground">加载中…</p>}>
        <ResetPasswordForm />
      </Suspense>
    </div>
  );
}
