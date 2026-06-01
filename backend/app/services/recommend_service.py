import re

from app.core.config import settings
from app.schemas.agent import RecommendProductItem, RecommendResponse
from app.schemas.product import Product
from app.services import product_service

from app.agents.recommend.graph import run_recommend_agent


def _format_form_message(
    budget: str, purpose: str, brand: str, motherboard: str
) -> str:
    return (
        f"请根据以下条件推荐 1–3 款显卡：\n"
        f"- 预算：{budget}\n"
        f"- 用途：{purpose}\n"
        f"- 偏好品牌：{brand}\n"
        f"- 主板型号：{motherboard}\n"
        "请评估主板 PCIe 插槽空间（如需加装网卡等扩展卡，避免推荐三槽厚重显卡），"
        "使用工具查询在售商品后给出分析，并在回复中明确写出每款商品的 id（如 rtx-4070-super）。"
    )


def _parse_budget_yuan(budget: str) -> float | None:
    numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", budget.replace(",", ""))]
    if not numbers:
        return None
    value = max(numbers)
    if value < 1000 and "万" in budget:
        value *= 10000
    return value


def _brand_matches(product: Product, brand_pref: str) -> bool:
    pref = brand_pref.strip().lower()
    if not pref or pref in ("不限", "无", "任意", "都可以", "无所谓", "没要求"):
        return True
    product_brand = product.brand.lower()
    if "nvidia" in pref or "英伟达" in pref or "n卡" in pref:
        return "nvidia" in product_brand
    if "amd" in pref or "超威" in pref or "a卡" in pref:
        return "amd" in product_brand
    return pref in product_brand.lower() or pref in product.name.lower()


def _motherboard_profile(motherboard: str, purpose: str) -> dict[str, bool | str]:
    text = f"{motherboard} {purpose}".lower()
    compact_keys = (
        "b460",
        "b560",
        "h410",
        "h510",
        "h610",
        "a520",
        "b550m",
        "b650m",
        "matx",
        "m-atx",
        "itx",
        "mini-itx",
        "小板",
        "紧凑",
        "迫击炮",
        "mortar",
        "迫击",
    )
    expansion_keys = ("网卡", "采集卡", "声卡", "扩展卡", "pcie卡", "wifi卡", "无线网卡")
    is_compact = any(k in text for k in compact_keys)
    needs_expansion = any(k in text for k in expansion_keys)
    return {
        "model": motherboard.strip() or "未填写",
        "is_compact": is_compact,
        "needs_expansion": needs_expansion,
        "slot_sensitive": is_compact or needs_expansion,
    }


def _estimate_gpu_slot_width(product: Product) -> float:
    tdp = 0
    if product.specs:
        tdp = int(product.specs.get("tdp_w", 0) or 0)
    if tdp >= 350 or product.price >= 10000:
        return 3.5
    if tdp >= 280 or product.price >= 7000:
        return 3.0
    if tdp >= 200:
        return 2.5
    return 2.0


def _slot_compatibility_note(product: Product, profile: dict[str, bool | str]) -> str:
    if not profile["slot_sensitive"]:
        return ""
    width = _estimate_gpu_slot_width(product)
    if width >= 3:
        return "（三槽较厚，小板可能挡住下方网卡/扩展卡插槽）"
    if width <= 2.5:
        return "（双槽设计，更适合需加装网卡的主板）"
    return ""


def _score_product(
    product: Product,
    budget_yuan: float | None,
    purpose: str,
    profile: dict[str, bool | str],
) -> float:
    score = 0.0
    purpose_l = purpose.lower()
    if budget_yuan is not None:
        if product.price <= budget_yuan:
            score += 50 + (budget_yuan - product.price) / max(budget_yuan, 1) * 20
        else:
            score -= (product.price - budget_yuan) / 1000
    if any(
        k in purpose_l
        for k in ("ai", "训练", "推理", "大模型", "深度学习", "渲染", "3d", "创作")
    ):
        score += product.vram_gb * 2
    if any(k in purpose_l for k in ("游戏", "电竞", "2k", "4k", "吃鸡", "3a")):
        score += min(product.price / 2000, 15)

    if profile["slot_sensitive"]:
        width = _estimate_gpu_slot_width(product)
        if width >= 3:
            score -= 35
        elif width <= 2.5:
            score += 20
        if profile["needs_expansion"] and width <= 2.5:
            score += 10
    return score


def _match_products_heuristic(
    budget: str,
    purpose: str,
    brand: str,
    motherboard: str,
    limit: int = 3,
) -> list[Product]:
    profile = _motherboard_profile(motherboard, purpose)
    budget_yuan = _parse_budget_yuan(budget)
    candidates = [
        p for p in product_service.list_products() if _brand_matches(p, brand)
    ]
    if budget_yuan is not None:
        in_budget = [p for p in candidates if p.price <= budget_yuan * 1.05]
        if in_budget:
            candidates = in_budget
    ranked = sorted(
        candidates,
        key=lambda p: _score_product(p, budget_yuan, purpose, profile),
        reverse=True,
    )
    return ranked[:limit] if ranked else product_service.list_products()[:limit]


def extract_products_from_text(text: str) -> list[Product]:
    catalog = {p.id: p for p in product_service.list_products()}
    found: list[Product] = []
    seen: set[str] = set()
    for product_id, product in catalog.items():
        if product_id in seen:
            continue
        if re.search(rf"\b{re.escape(product_id)}\b", text, re.I):
            found.append(product)
            seen.add(product_id)
    for product in catalog.values():
        if product.id in seen:
            continue
        if product.name in text:
            found.append(product)
            seen.add(product.id)
    return found[:3]


def to_product_items(products: list[Product]) -> list[RecommendProductItem]:
    return [
        RecommendProductItem(
            id=p.id,
            name=p.name,
            price=p.price,
            brand=p.brand,
        )
        for p in products
    ]


def _motherboard_advice(profile: dict[str, bool | str]) -> str:
    if not profile["slot_sensitive"]:
        return ""
    model = profile["model"]
    lines = [
        "",
        "【主板兼容提示】",
        f"您的主板为「{model}」。此类 M-ATX / 紧凑主板 PCIe 插槽间距有限，",
    ]
    if profile["needs_expansion"]:
        lines.append(
            "且您可能需要加装网卡等扩展卡，建议优先选择双槽、厚度适中的显卡，"
            "避免三槽旗舰卡挡住下方 x1 插槽。"
        )
    else:
        lines.append(
            "若计划加装网卡、采集卡等扩展设备，同样建议避开三槽厚重显卡。"
        )
    return "\n".join(lines)


def _build_fallback_message(
    budget: str,
    purpose: str,
    brand: str,
    motherboard: str,
    products: list[Product],
) -> str:
    profile = _motherboard_profile(motherboard, purpose)
    lines = [
        "根据您填写的需求，为您匹配以下显卡（综合预算、用途与主板兼容性）：",
        f"· 预算：{budget}",
        f"· 用途：{purpose}",
        f"· 偏好品牌：{brand}",
        f"· 主板型号：{motherboard}",
    ]
    lines.append(_motherboard_advice(profile))
    lines.append("")
    for i, p in enumerate(products, 1):
        slot_note = _slot_compatibility_note(p, profile)
        lines.append(
            f"{i}. {p.name}（{p.brand}）— ¥{p.price:,.0f}，{p.vram_gb}GB 显存{slot_note}。{p.description}"
        )
    lines.append("\n点击下方商品链接可查看详情并购买。")
    return "\n".join(line for line in lines if line is not None)


def recommend_from_form(
    budget: str, purpose: str, brand: str, motherboard: str = "未填写"
) -> RecommendResponse:
    budget = budget.strip()
    purpose = purpose.strip()
    brand = (brand or "不限").strip() or "不限"
    motherboard = (motherboard or "未填写").strip() or "未填写"

    products = _match_products_heuristic(budget, purpose, brand, motherboard)
    message = _build_fallback_message(budget, purpose, brand, motherboard, products)

    if settings.deepseek_api_key:
        try:
            agent_text = run_recommend_agent(
                _format_form_message(budget, purpose, brand, motherboard)
            )
            extracted = extract_products_from_text(agent_text)
            if extracted:
                products = extracted
            if agent_text.strip():
                message = agent_text.strip()
                if _motherboard_profile(motherboard, purpose)["slot_sensitive"]:
                    advice = _motherboard_advice(
                        _motherboard_profile(motherboard, purpose)
                    )
                    if advice and advice not in message:
                        message = f"{message}\n{advice}"
        except Exception:
            pass

    return RecommendResponse(message=message, products=to_product_items(products))
