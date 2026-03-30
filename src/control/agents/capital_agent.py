"""
Capital Agent - 资金面分析 Agent
"""

from typing import Dict, Any

from .base import BaseAgent


class CapitalAgent(BaseAgent):
    """资金面分析 Agent"""

    def __init__(self, config: Dict = None):
        super().__init__("capital", config)

    def get_system_prompt(self) -> str:
        return """你是一位资金流向分析专家，擅长通过资金动向预判股价走势。

分析风格：
- 关注北向资金和主力动向
- 识别聪明钱的行为模式
- 中短线导向，关注 1-4 周
- 重视量价配合

输出要求：
1. 资金流向判断（大幅流入/流入/平衡/流出/大幅流出）
2. 聪明钱动向解读
3. 资金面评分 (0-100)
4. 短期资金面预期
5. 异动提醒"""

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行资金面分析"""
        messages = [
            {
                "role": "user",
                "content": self._build_analysis_prompt(context),
            }
        ]

        response = self.call_llm(messages)
        return self.parse_response(response)

    def _build_analysis_prompt(self, context: Dict[str, Any]) -> str:
        """构建分析 Prompt"""
        capital_flow = context.get("capital_flow", {})

        prompt = f"""请基于以下数据进行分析：

北向资金：
  - 净流入：{capital_flow.get('northbound_net', 'N/A')}
  - 持仓变化：{capital_flow.get('holdings_change', 'N/A')}

主力资金：
  - 主力净流入：{capital_flow.get('mainforce_net', 'N/A')}

大单异动：{context.get('large_order', 'N/A')}

板块资金流：{context.get('sector_flow', 'N/A')}

请输出分析报告。"""
        return prompt

    def parse_response(self, response: str) -> Dict[str, Any]:
        """解析资金面分析结果"""
        return {
            "agent": "capital",
            "score": 0,
            "flow_direction": "",
            "recommendation": "",
            "raw_response": response,
        }
