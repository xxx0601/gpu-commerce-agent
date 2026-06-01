"""统一 Tool Calling 注册中心。"""

from dataclasses import dataclass, field

from langchain_core.tools import BaseTool


@dataclass
class ToolRegistry:
    """按 Agent 名称分组管理 LangChain Tools。"""

    _tools: dict[str, list[BaseTool]] = field(default_factory=dict)

    def register(self, agent_name: str, tools: list[BaseTool]) -> None:
        self._tools[agent_name] = tools

    def get_tools(self, agent_name: str) -> list[BaseTool]:
        return list(self._tools.get(agent_name, []))

    def all_tools(self) -> list[BaseTool]:
        seen: set[str] = set()
        out: list[BaseTool] = []
        for tools in self._tools.values():
            for t in tools:
                if t.name not in seen:
                    seen.add(t.name)
                    out.append(t)
        return out

    def list_agents(self) -> list[str]:
        return list(self._tools.keys())


registry = ToolRegistry()
