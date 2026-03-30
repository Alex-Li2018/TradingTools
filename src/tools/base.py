"""
Base Tool - 工具基类
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseTool(ABC):
    """工具基类"""

    def __init__(self, config: Dict = None):
        self.config = config or {}

    @abstractmethod
    def execute(self, **kwargs) -> Any:
        """执行工具"""
        pass

    def validate_input(self, **kwargs) -> bool:
        """验证输入参数"""
        return True

    def get_description(self) -> str:
        """获取工具描述"""
        return self.__doc__ or ""
