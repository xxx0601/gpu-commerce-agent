"""编排器意图规则：区分「政策咨询」与「办理退款」。"""

import re

from app.services.address_validation import (
    is_reference_only_message,
    looks_like_physical_address,
)

# 用户明确要执行退款/退货操作
_EXPLICIT_REFUND_RE = re.compile(
    r"(申请退款|我要退款|我要退|我想退|我要退货|我想退货|帮我退款|帮我退|帮我退货|"
    r"退钱|取消订单|办理退款|处理退款|退款申请|给我退|给我退货|"
    r"订单.{0,12}(退款|退货|取消)|(?:退款|退货).{0,12}订单)",
    re.IGNORECASE,
)

# 询问规则/政策，而非办理业务
_POLICY_INQUIRY_RE = re.compile(
    r"(吗\s*$|么\s*$|\?|？|"
    r"是否|能不能|可不可以|可以吗|有没有|支不支持|"
    r"支持.{0,16}[吗么？?]|"
    r"怎么.{0,8}(政策|规定|条件|流程)|"
    r"什么是|哪些.{0,8}(政策|规定|条件)|"
    r"政策|规定|条例|保修期|质保期|无理由)",
    re.IGNORECASE,
)

# 已付款未收货场景下修改收货地址
_ADDRESS_CHANGE_RE = re.compile(
    r"(改地址|修改地址|更改地址|变更地址|换地址|地址错了|地址填错|填错地址|"
    r"收货地址|送货地址|寄错地址|地址写错|改一下地址|新地址|改址|地址不对|"
    r"写错地址|发错地址|拦截|改一下收货|新地址是|地址改为)",
    re.IGNORECASE,
)

# 保留模块内引用（re-export）
__all__ = [
    "is_address_change_request",
    "is_explicit_refund_request",
    "looks_like_policy_inquiry",
    "looks_like_physical_address",
    "is_reference_only_message",
]


def is_address_change_request(message: str) -> bool:
    text = message.strip()
    if not text:
        return False
    if is_reference_only_message(text):
        return True
    if bool(_ADDRESS_CHANGE_RE.search(text)):
        return True
    return looks_like_physical_address(text)


def is_explicit_refund_request(message: str) -> bool:
    text = message.strip()
    if not text:
        return False
    if is_address_change_request(text):
        return False
    if re.search(
        r"不.{0,4}(?:退款|退货)|(?:不是|并非|不要|不想).{0,6}(?:退款|退货)",
        text,
    ):
        return False
    return bool(_EXPLICIT_REFUND_RE.search(text))


def looks_like_policy_inquiry(message: str) -> bool:
    text = message.strip()
    if not text:
        return False
    return bool(_POLICY_INQUIRY_RE.search(text))
