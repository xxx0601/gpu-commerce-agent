import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface PasswordFieldsProps {
  password: string;
  confirmPassword: string;
  onPasswordChange: (value: string) => void;
  onConfirmChange: (value: string) => void;
  passwordId?: string;
  confirmId?: string;
  passwordLabel?: string;
  confirmLabel?: string;
}

export function PasswordFields({
  password,
  confirmPassword,
  onPasswordChange,
  onConfirmChange,
  passwordId = "password",
  confirmId = "confirm-password",
  passwordLabel = "密码（至少 6 位）",
  confirmLabel = "确认密码",
}: PasswordFieldsProps) {
  return (
    <>
      <div className="space-y-2">
        <Label htmlFor={passwordId}>{passwordLabel}</Label>
        <Input
          id={passwordId}
          type="password"
          value={password}
          onChange={(e) => onPasswordChange(e.target.value)}
          minLength={6}
          autoComplete="new-password"
          required
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor={confirmId}>{confirmLabel}</Label>
        <Input
          id={confirmId}
          type="password"
          value={confirmPassword}
          onChange={(e) => onConfirmChange(e.target.value)}
          minLength={6}
          autoComplete="new-password"
          required
        />
      </div>
    </>
  );
}
