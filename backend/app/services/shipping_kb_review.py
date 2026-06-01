"""基于商家知识库（运费、物流、配送范围）审核收货地址。"""

import json
import logging
import re
from dataclasses import dataclass

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm import get_llm
from app.rag import chroma_store
from app.rag.category_rag import format_category_context
from app.services import knowledge_service

logger = logging.getLogger(__name__)

# 从面向用户的文案中剥离内部依据、知识库、文档名等
_CUSTOMER_TEXT_STRIP_RES = [
    re.compile(r"[（(]依据[^）)]*[）)]"),
    re.compile(r"[（(]依据商家文档[^）)]*[）)]"),
    re.compile(r"^根据[^，,。\n]{0,36}知识库[，,：:\s]*", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^系统已根据[^，,。\n]{0,48}审核[：:\s]*", re.IGNORECASE | re.MULTILINE),
    re.compile(r"知识库未明确提及[^，,。；\n]*[，,。；]?", re.IGNORECASE),
    re.compile(r"建议在商家后台[^。]*[。]?", re.IGNORECASE),
    re.compile(r"（知识库未配置[^）)]*）"),
    re.compile(r"依据[：:]\s*[^\s，,。；]+"),
    re.compile(r"\S+\.txt\b"),
]


def sanitize_customer_text(text: str) -> str:
    """去掉知识库/依据/文档名等内部信息，仅保留用户可读的说明。"""
    if not text:
        return ""
    t = text.strip()
    for pat in _CUSTOMER_TEXT_STRIP_RES:
        t = pat.sub("", t)
    t = re.sub(r"[，,；;]{2,}", "，", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip().strip("，,。；;：:")

_SHIPPING_TOPIC_RE = re.compile(
    r"(运费|物流|发货|配送|包邮|快递|偏远|不发货|截单|顺丰|三通)",
    re.IGNORECASE,
)
_NO_SHIP_STRICT_RE = re.compile(
    r"(港澳台|香港|澳门|台湾|海外|国外|钓鱼岛)",
    re.IGNORECASE,
)
_REMOTE_HINT_RE = re.compile(
    r"(新疆|西藏|内蒙古|青海|宁夏|甘肃|兴安盟|呼伦贝尔|阿拉善)",
    re.IGNORECASE,
)


@dataclass
class AddressLogisticsVerdict:
    can_ship: bool
    no_ship_reason: str = ""
    surcharge_amount: float = 0.0
    surcharge_reason: str = ""
    kb_reference: str = ""

    @property
    def requires_surcharge(self) -> bool:
        return self.surcharge_amount > 0


def _is_shipping_category(cat) -> bool:
    blob = f"{cat.name} {cat.description or ''} {cat.keywords or ''}"
    return cat.doc_type == "logistics" or bool(_SHIPPING_TOPIC_RE.search(blob))


def format_merchant_shipping_kb_context(address: str, *, n_results: int = 5) -> str:
    """汇总商家文档中与运费、配送、发货相关的知识库片段。"""
    blocks: list[str] = []
    seen_doc_types: set[str] = set()

    try:
        categories = [
            c for c in knowledge_service.list_categories() if _is_shipping_category(c)
        ]
    except Exception as exc:
        logger.warning("list_categories failed: %s", exc)
        categories = []

    if not categories:
        blocks.append(
            format_category_context(
                f"{address} 运费 配送 不发货",
                "logistics",
                "发货与物流",
                n_results=n_results,
            )
        )
    else:
        for cat in categories:
            query = f"{address} {cat.name} 运费 配送 发货"
            if cat.doc_type not in seen_doc_types:
                seen_doc_types.add(cat.doc_type)
            ctx = format_category_context(
                query, cat.doc_type, cat.name, n_results=n_results
            )
            blocks.append(f"### 【{cat.name}】\n{ctx}")

    try:
        global_hits = chroma_store.search(
            f"{address} 运费 偏远地区 配送 不发货 包邮",
            n_results=8,
        )
        extra: list[str] = []
        for i, hit in enumerate(global_hits, 1):
            content = hit.get("content") or ""
            if not _SHIPPING_TOPIC_RE.search(content) and not _SHIPPING_TOPIC_RE.search(
                hit.get("source") or ""
            ):
                continue
            extra.append(
                f"[{i}] 来源: {hit.get('source', '未知')}\n{content[:800]}"
            )
        if extra:
            blocks.append("### 【知识库检索·运费与配送】\n" + "\n\n".join(extra))
    except Exception as exc:
        logger.warning("global shipping KB search failed: %s", exc)

    return "\n\n".join(blocks) if blocks else "（商家暂未上传运费/物流类知识库文档）"


def _parse_llm_verdict(raw: str) -> dict | None:
    text = raw.strip()
    if "{" not in text:
        return None
    try:
        snippet = text[text.index("{") : text.rindex("}") + 1]
        return json.loads(snippet)
    except (json.JSONDecodeError, ValueError):
        return None


def _fallback_verdict(address: str, kb_empty: bool) -> AddressLogisticsVerdict:
    match = _NO_SHIP_STRICT_RE.search(address)
    if match:
        return AddressLogisticsVerdict(
            can_ship=False,
            no_ship_reason=f"收货地「{match.group(1)}」不在配送范围，无法发货",
        )
    remote = _REMOTE_HINT_RE.search(address)
    if remote and kb_empty:
        label = remote.group(1)
        return AddressLogisticsVerdict(
            can_ship=True,
            surcharge_amount=30.0,
            surcharge_reason=f"收货地「{label}」属于偏远地区，需补运费差价",
            kb_reference="平台默认偏远运费规则",
        )
    return AddressLogisticsVerdict(can_ship=True)


def review_address_with_merchant_kb(address: str) -> AddressLogisticsVerdict:
    """
    结合商家知识库判断：能否发货、是否需补运费。
    决策必须以【商家知识库】为依据；无相关内容时再使用平台默认规则。
    """
    text = address.strip()
    if not text:
        return AddressLogisticsVerdict(
            can_ship=False,
            no_ship_reason="未填写收货地址",
        )

    kb_context = format_merchant_shipping_kb_context(text)
    kb_empty = "暂无相关内容" in kb_context or kb_context.startswith("（商家暂未上传")

    system = SystemMessage(
        content=(
            "你是商城物流审核助手。必须根据下方【商家知识库】审核收货地址，"
            "尤其关注运费、配送范围、不发货地区、偏远加价等条款。\n"
            "只输出一行 JSON，字段：\n"
            '{"can_ship":bool,"no_ship_reason":string,'
            '"extra_freight_applies":bool,"extra_freight_yuan":number,'
            '"freight_reason":string,"kb_reference":string}\n'
            "规则：\n"
            "1. can_ship=false 仅当知识库明确该地区不发货/不支持配送，"
            "或属于港澳台、海外等无法大陆快递直邮的地区。\n"
            "2. 大陆偏远省区若知识库写明需加收运费（如新疆加20-40元），"
            "则 can_ship=true 且 extra_freight_applies=true，"
            "amount 取知识库区间合理值（如写20-40取30）。\n"
            "3. 未提及加价且非明确禁运区 → extra_freight_applies=false。\n"
            "4. freight_reason、no_ship_reason 用通俗中文说明原因，"
            "禁止出现「知识库」「依据」「文档」「.txt」等字样；"
            "kb_reference 仅内部填写来源，不会展示给用户。\n"
            f"\n【商家知识库】\n{kb_context}"
        )
    )
    user = HumanMessage(content=f"待审核收货地址：{text}")

    try:
        result = get_llm().invoke([system, user])
        data = _parse_llm_verdict(result.content or "")
        if data is not None:
            can_ship = bool(data.get("can_ship", True))
            no_reason = str(data.get("no_ship_reason") or "").strip()[:300]
            applies = bool(data.get("extra_freight_applies"))
            amount = round(float(data.get("extra_freight_yuan") or 0), 2)
            freight_reason = str(data.get("freight_reason") or "").strip()[:300]
            kb_ref = str(data.get("kb_reference") or "").strip()[:120]

            if not can_ship:
                return AddressLogisticsVerdict(
                    can_ship=False,
                    no_ship_reason=sanitize_customer_text(
                        no_reason or "该地区不在商家配送范围，无法发货"
                    ),
                    kb_reference=kb_ref,
                )
            if applies and amount > 0:
                reason = sanitize_customer_text(
                    freight_reason or "收货地址所在地区需补运费差价"
                )
                return AddressLogisticsVerdict(
                    can_ship=True,
                    surcharge_amount=amount,
                    surcharge_reason=reason or "收货地址所在地区需补运费差价",
                    kb_reference=kb_ref,
                )
            return AddressLogisticsVerdict(can_ship=True, kb_reference=kb_ref)
    except Exception as exc:
        logger.warning("shipping KB LLM review failed: %s", exc)

    return _fallback_verdict(text, kb_empty)
