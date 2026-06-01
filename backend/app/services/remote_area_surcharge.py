"""根据商家知识库判断配送范围与偏远运费（兼容旧调用方）。"""

from dataclasses import dataclass

from app.services.shipping_kb_review import (
    AddressLogisticsVerdict,
    review_address_with_merchant_kb,
)


@dataclass
class RemoteSurcharge:
    amount: float
    reason: str
    region_label: str | None = None

    @property
    def requires_payment(self) -> bool:
        return self.amount > 0


def check_undeliverable_region(address: str) -> tuple[bool, str | None]:
    verdict = review_address_with_merchant_kb(address)
    if not verdict.can_ship:
        return True, verdict.no_ship_reason or "该地区不在商户配送范围，无法发货"
    return False, None


def calculate_remote_surcharge(address: str) -> RemoteSurcharge:
    verdict = review_address_with_merchant_kb(address)
    if verdict.requires_surcharge:
        return RemoteSurcharge(
            amount=verdict.surcharge_amount,
            reason=verdict.surcharge_reason,
            region_label=verdict.kb_reference or None,
        )
    return RemoteSurcharge(amount=0.0, reason="")


def get_logistics_verdict(address: str) -> AddressLogisticsVerdict:
    """供付款后审核、改址等场景直接使用的统一结论。"""
    return review_address_with_merchant_kb(address)
