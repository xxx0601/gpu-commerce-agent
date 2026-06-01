"use client";

import { Loader2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { RequireAuth } from "@/components/auth/RequireAuth";
import { PasswordFields } from "@/components/auth/PasswordFields";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { changePassword } from "@/lib/api-client";
import { passwordsMatch } from "@/lib/password";

export function ChangePasswordForm() {
  return (
    <RequireAuth redirectTo="/account/password">
      <ChangePasswordContent />
    </RequireAuth>
  );
}

function ChangePasswordContent() {
  const router = useRouter();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const mismatch = passwordsMatch(newPassword, confirmPassword);
    if (mismatch) {
      setError(mismatch);
      return;
    }
    if (currentPassword === newPassword) {
      setError("新密码不能与当前密码相同");
      return;
    }
    setLoading(true);
    setError(null);
    setSuccess(false);
    try {
      await changePassword(currentPassword, newPassword, confirmPassword);
      setSuccess(true);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setTimeout(() => router.push("/"), 1500);
    } catch (err) {
      setError(err instanceof Error ? err.message : "修改失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="w-full max-w-md">
      <CardHeader>
        <CardTitle>修改密码</CardTitle>
        <p className="text-sm text-muted-foreground">
          请先验证当前密码，再设置新密码。
        </p>
      </CardHeader>
      <CardContent>
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="current-password">当前密码</Label>
            <Input
              id="current-password"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </div>
          <PasswordFields
            password={newPassword}
            confirmPassword={confirmPassword}
            onPasswordChange={setNewPassword}
            onConfirmChange={setConfirmPassword}
            passwordId="new-password"
            confirmId="confirm-new-password"
            passwordLabel="新密码（至少 6 位）"
            confirmLabel="确认新密码"
          />
          {error && <p className="text-sm text-destructive">{error}</p>}
          {success && (
            <p className="text-sm text-green-600 dark:text-green-400">
              密码已修改，即将返回首页…
            </p>
          )}
          <Button type="submit" className="w-full" disabled={loading || success}>
            {loading ? <Loader2 className="size-4 animate-spin" /> : "保存新密码"}
          </Button>
          <p className="text-center text-sm text-muted-foreground">
            <Link href="/" className="text-primary underline">
              返回首页
            </Link>
          </p>
        </form>
      </CardContent>
    </Card>
  );
}
