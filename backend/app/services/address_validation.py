"""收货地址格式校验、指代语检测、与订单原地址比对。"""

import re

_PHONE_RE = re.compile(r"1[3-9]\d{9}")
_LOCATION_MARKERS_RE = re.compile(
    r"(省|市|自治区|特别行政区|区|县|路|街|号|栋|大厦|小区|镇|乡|村)"
)

# 用户仅指代旧地址、未给出新地址正文
_REFERENCE_ONLY_RE = re.compile(
    r"^(?:该|这|此|上面|上述|原来|就)?\s*地址\s*[。.!！?？]*$"
    r"|^(?:改成|改为|换为|用|就)\s*(?:该|这|此|上面|上述)?\s*地址\s*[。.!！?？]*$"
    r"|^地址\s*(?:就|是)\s*(?:该|这|此|上面|上述)\s*[。.!！?？]*$",
    re.IGNORECASE,
)

# 下单确认：姓名、电话单独填写，地址栏只写省市区 + 门牌
_CHECKOUT_LOCATION_GUIDE = (
    "请填写收货地址：省 + 市 + 区/县 + 街道门牌\n"
    "示例：广东省深圳市南山区科技园南路 1 号"
)

# 运输中改址：一行内写全（含姓名、电话）
_ADDRESS_CHANGE_GUIDE = (
    "请按以下格式书写【完整新收货地址】（一行内）：\n"
    "省 + 市 + 区/县 + 街道门牌 + 收件人姓名 + 手机号\n"
    "示例：广东省深圳市南山区科技园南路 1 号，张三，13800138000"
)


def checkout_location_format_guide() -> str:
    return _CHECKOUT_LOCATION_GUIDE


def address_change_format_guide() -> str:
    return _ADDRESS_CHANGE_GUIDE


def address_format_guide() -> str:
    """改址场景说明（兼容旧调用）。"""
    return address_change_format_guide()


def normalize_address(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"[\s,，。；;、\-—]+", "", t)
    return t


def addresses_equivalent(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    na, nb = normalize_address(a), normalize_address(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    if len(na) >= 8 and len(nb) >= 8 and (na in nb or nb in na):
        return True
    return False


def is_reference_only_message(message: str) -> bool:
    text = message.strip()
    if not text:
        return False
    if looks_like_physical_address(text):
        return False
    if _REFERENCE_ONLY_RE.match(text):
        return True
    if len(text) <= 12 and "地址" in text and not _PHONE_RE.search(text):
        if not _LOCATION_MARKERS_RE.search(text) or text.count("省") + text.count("市") < 1:
            return True
    return False


def looks_like_physical_address(message: str) -> bool:
    """用户粘贴的完整改址信息（含电话与行政区划）。"""
    text = message.strip()
    if len(text) < 10:
        return False
    has_phone = bool(_PHONE_RE.search(text))
    markers = _LOCATION_MARKERS_RE.findall(text)
    if has_phone and len(markers) >= 1:
        return True
    if len(markers) >= 2 and len(text) >= 12:
        return True
    return False


def _validate_location_core(text: str, *, min_len: int = 8) -> tuple[bool, str | None]:
    if len(text) < min_len:
        return False, "地址过短，信息不完整"
    markers = _LOCATION_MARKERS_RE.findall(text)
    if len(markers) < 2:
        return False, "需包含省/市/区（县）及街道门牌等层级信息"
    if not (
        "省" in text
        or "市" in text
        or "自治区" in text
        or "特别行政区" in text
        or re.search(r"(新疆|内蒙古|西藏|宁夏|广西|香港|澳门)", text)
    ):
        return False, "需写明省级或直辖市等行政区划"
    if not re.search(r"(路|街|号|栋|大厦|小区|镇|乡|村|\d)", text):
        return False, "需包含街道、门牌号或小区楼栋等详细位置"
    return True, None


def validate_checkout_location(address: str) -> tuple[bool, str | None]:
    """下单时地址栏：仅校验省市区 + 门牌（姓名、电话在其它字段）。"""
    text = address.strip()
    return _validate_location_core(text, min_len=8)


def validate_address_change_format(address: str) -> tuple[bool, str | None]:
    """改址：一行内需含手机号。"""
    text = address.strip()
    ok, detail = _validate_location_core(text, min_len=12)
    if not ok:
        return ok, detail
    if not _PHONE_RE.search(text):
        return False, "改址请在同一行内写明 11 位手机号（含收件人姓名）"
    return True, None


def validate_address_format(address: str) -> tuple[bool, str | None]:
    """兼容旧名：等同改址完整格式校验。"""
    return validate_address_change_format(address)


def format_checkout_validation_message(detail: str | None = None) -> str:
    extra = f"\n原因：{detail}" if detail else ""
    return f"{_CHECKOUT_LOCATION_GUIDE}{extra}"


def format_validation_message(detail: str | None = None) -> str:
    extra = f"\n原因：{detail}" if detail else ""
    return f"{_ADDRESS_CHANGE_GUIDE}{extra}"
