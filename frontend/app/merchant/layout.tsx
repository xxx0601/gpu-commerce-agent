import { MerchantAuthProvider } from "@/components/merchant/MerchantAuthProvider";
import { MerchantHeader } from "@/components/merchant/MerchantHeader";

export default function MerchantLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <MerchantAuthProvider>
      <MerchantHeader />
      <main className="flex flex-1 flex-col">{children}</main>
    </MerchantAuthProvider>
  );
}
