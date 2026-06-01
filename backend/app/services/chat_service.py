import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.schemas.chat import ChatMessage
from app.services import product_service

SYSTEM_PROMPT = """你是「AI GPU Commerce」显卡商城的智能购物助手。
你的职责：根据用户需求推荐合适的显卡、解释规格差异、解答购买相关问题。
回答请简洁、专业，使用中文。若用户想下单，引导其在商品详情页点击「立即购买」完成下单。
当前在售商品（仅供参考）：
{catalog}
"""


def _build_catalog_summary() -> str:
    lines: list[str] = []
    for p in product_service.list_products():
        lines.append(
            f"- {p.id}: {p.name}, ¥{p.price:.0f}, {p.vram_gb}GB 显存 — {p.description}"
        )
    return "\n".join(lines)


def _to_api_messages(messages: list[ChatMessage]) -> list[dict[str, str]]:
    api_messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT.format(catalog=_build_catalog_summary()),
        }
    ]
    for msg in messages:
        if msg.role == "system":
            continue
        api_messages.append({"role": msg.role, "content": msg.content})
    return api_messages


async def complete_chat(messages: list[ChatMessage]) -> str:
    if not settings.deepseek_api_key:
        raise HTTPException(
            status_code=503,
            detail="DeepSeek API key not configured. Set DEEPSEEK_API_KEY in backend/.env",
        )

    url = f"{settings.deepseek_base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": settings.deepseek_model,
        "messages": _to_api_messages(messages),
        "temperature": 0.7,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                url,
                headers={
                    "Authorization": f"Bearer {settings.deepseek_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:500] if exc.response else str(exc)
        raise HTTPException(
            status_code=502,
            detail=f"DeepSeek API error: {detail}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to reach DeepSeek API: {exc}",
        ) from exc

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Unexpected response format from DeepSeek API",
        ) from exc
