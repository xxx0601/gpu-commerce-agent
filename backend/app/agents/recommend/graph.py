from functools import lru_cache

from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from app.agents.llm import get_llm
from app.agents.registry import registry

RECOMMEND_SYSTEM = """你是 GPU 商城的「显卡推荐专家」Agent。
请根据用户需求，结合工具返回的商品列表与知识库内容，给出 1–3 款最合适的显卡推荐。
需综合考虑：预算、用途、品牌偏好、主板型号与 PCIe 插槽兼容性。
若用户主板为 B460/H510 等 M-ATX 小板，或需额外安装网卡/采集卡，应优先推荐占用插槽较少的双风扇显卡，
避免三槽厚重旗舰卡挡住下方 PCIe x1 扩展位。
输出格式：
1. 简要分析用户需求（含主板兼容性与扩展卡空间）
2. 推荐显卡（每款必须写明商品 id，如 rtx-4070-super，以及名称、价格、显存、厚度/插槽占用及理由）
3. 结尾提示用户点击下方商品链接查看详情
务必使用工具获取最新商品与知识库信息，不要编造不存在的型号或 id。"""


@lru_cache
def get_recommend_agent():
    return create_react_agent(
        get_llm(),
        registry.get_tools("recommend"),
        prompt=RECOMMEND_SYSTEM,
    )


def run_recommend_agent(user_message: str) -> str:
    agent = get_recommend_agent()
    result = agent.invoke(
        {"messages": [HumanMessage(content=user_message)]},
    )
    messages = result.get("messages", [])
    for msg in reversed(messages):
        if getattr(msg, "type", None) == "ai" or msg.__class__.__name__ == "AIMessage":
            content = getattr(msg, "content", "")
            if isinstance(content, str) and content.strip():
                return content
            if isinstance(content, list):
                texts = [b.get("text", "") for b in content if isinstance(b, dict)]
                return "\n".join(t for t in texts if t)
    return "暂时无法生成推荐，请稍后重试。"
