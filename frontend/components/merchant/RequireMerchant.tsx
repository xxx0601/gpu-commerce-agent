"use client";

import { Loader2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useMerchantAuth } from "@/components/merchant/MerchantAuthProvider";

export function RequireMerchant({ children }: { children: React.ReactNode }) {
  const { merchant, loading } = useMerchantAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !merchant) {
      router.replace("/merchant/login");
    }
  }, [loading, merchant, router]);

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center py-24">
        <Loader2 className="size-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (!merchant) {
    return null;
  }

  return <>{children}</>;
}
