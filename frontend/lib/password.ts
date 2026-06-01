export function passwordsMatch(
  password: string,
  confirm: string,
): string | null {
  if (password !== confirm) {
    return "两次输入的密码不一致";
  }
  if (password.length < 6) {
    return "密码至少需要 6 位";
  }
  return null;
}
