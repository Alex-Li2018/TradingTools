"""
Base Agent - Agent 基类
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import os


class BaseAgent(ABC):
    """Agent 基类"""

    def __init__(self, name: str, config: Dict = None):
        self.name = name
        self.config = config or {}
        self.model = self.config.get("model", "claude-sonnet-4")
        self.temperature = self.config.get("temperature", 0.3)
        self.max_tokens = self.config.get("max_tokens", 2000)
        self._initialized = False

    @abstractmethod
    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行分析

        Args:
            context: 分析上下文

        Returns:
            分析结果
        """
        pass

    @abstractmethod
    def get_system_prompt(self) -> str:
        """获取 System Prompt"""
        pass

    def initialize(self) -> bool:
        """初始化 Agent"""
        self._initialized = True
        return True

    def is_ready(self) -> bool:
        """检查是否就绪"""
        return self._initialized

    def call_llm(self, messages: List[Dict]) -> str:
        """
        调用 LLM

        Args:
            messages: 消息列表

        Returns:
            LLM 响应
        """
        try:
            from anthropic import Anthropic

            client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

            response = client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=messages,
                system=self.get_system_prompt(),
            )

            return response.content[0].text
        except Exception as e:
            return f"LLM 调用失败：{e}"

    def parse_response(self, response: str) -> Dict[str, Any]:
        """解析 LLM 响应"""
        # 默认实现，子类可重写
        return {"raw_response": response}
