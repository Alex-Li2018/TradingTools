"""
Tool Registry - 工具注册表
"""

from typing import Dict, Type, Any
from .base import BaseTool


class ToolRegistry:
    """工具注册表，支持动态加载和查找工具"""

    _registry: Dict[str, Dict[str, Type[BaseTool]]] = {
        "technical": {},
        "fundamental": {},
        "capital": {},
        "sentiment": {},
    }

    @classmethod
    def register(cls, category: str, name: str, tool_class: Type[BaseTool]) -> None:
        """注册一个工具"""
        if category not in cls._registry:
            cls._registry[category] = {}
        cls._registry[category][name] = tool_class

    @classmethod
    def get(cls, category: str, name: str) -> Type[BaseTool]:
        """获取一个工具类"""
        if category in cls._registry and name in cls._registry[category]:
            return cls._registry[category][name]
        raise ValueError(f"Tool not found: {category}.{name}")

    @classmethod
    def list_tools(cls, category: str = None) -> Dict[str, Any]:
        """列出所有已注册的工具"""
        if category:
            return {category: list(cls._registry.get(category, {}).keys())}
        return {k: list(v.keys()) for k, v in cls._registry.items()}

    @classmethod
    def create(cls, category: str, name: str, config: dict = None) -> BaseTool:
        """创建一个工具实例"""
        tool_class = cls.get(category, name)
        return tool_class(config or {})
