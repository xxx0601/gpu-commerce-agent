import { PayOrderPageClient } from "@/components/orders/PayOrderPageClient";

interface PayOrderPageProps {
  params: Promise<{ id: string }>;
}

export default async function PayOrderPage({ params }: PayOrderPageProps) {
  const { id } = await params;
  return <PayOrderPageClient orderId={id} />;
}
