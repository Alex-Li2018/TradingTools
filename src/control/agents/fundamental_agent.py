"""
Fundamental Agent - 基本面分析 Agent
"""

from typing import Dict, Any

from .base import BaseAgent


class FundamentalAgent(BaseAgent):
    """基本面分析 Agent"""

    def __init__(self, config: Dict = None):
        super().__init__("fundamental", config or {"temperature": 0.2})

    def get_system_prompt(self) -> str:
        return """你是一位专业的 A 股基本面分析师，擅长挖掘公司内在价值。

分析风格：
- 注重财务数据质量和持续性
- 关注行业竞争格局
- 长线导向，关注 1-3 年价值
- 保守估值，重视安全边际

输出要求：
1. 估值判断（高估/合理/低估）及对比依据
2. 公司质地评价（优秀/良好/一般/较差）
3. 基本面评分 (0-100)
4. 长期投资价值评估
5. 主要风险因素"""

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行基本面分析"""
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
        financials = context.get("financials", {})

        prompt = f"""请基于以下数据进行分析：

估值指标：
  - PE: {financials.get('pe', 'N/A')}
  - PB: {financials.get('pb', 'N/A')}
  - PEG: {financials.get('peg', 'N/A')}

成长指标：
  - 营收增长：{financials.get('revenue_growth', 'N/A')}
  - 利润增长：{financials.get('profit_growth', 'N/A')}

盈利能力：
  - ROE: {financials.get('roe', 'N/A')}
  - 毛利率：{financials.get('gross_margin', 'N/A')}

行业对比：{context.get('peer_comparison', 'N/A')}

请输出分析报告。"""
        return prompt

    def parse_response(self, response: str) -> Dict[str, Any]:
        """解析基本面分析结果"""
        return {
            "agent": "fundamental",
            "score": 0,
            "valuation": "",
            "quality": "",
            "recommendation": "",
            "raw_response": response,
        }
