"""
Technical Agent - 技术面分析 Agent
"""

from typing import Dict, Any

from .base import BaseAgent


class TechnicalAgent(BaseAgent):
    """技术面分析 Agent"""

    def __init__(self, config: Dict = None):
        super().__init__("technical", config)

    def get_system_prompt(self) -> str:
        return """你是一位经验丰富的 A 股技术分析师，擅长通过 K 线图和技术指标分析股票走势。

分析风格：
- 注重价格行为和成交量配合
- 善于识别经典技术形态
- 给出明确的支撑位和阻力位
- 短线导向，关注 1-4 周走势

输出要求：
1. 趋势判断（上涨/下跌/震荡）及理由
2. 关键支撑位和阻力位（具体价格）
3. 技术面评分 (0-100)
4. 操作建议（买入/卖出/观望）及建议价位
5. 止损位建议"""

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行技术面分析"""
        # 准备分析数据
        messages = [
            {
                "role": "user",
                "content": self._build_analysis_prompt(context),
            }
        ]

        # 调用 LLM
        response = self.call_llm(messages)

        # 解析结果
        return self.parse_response(response)

    def _build_analysis_prompt(self, context: Dict[str, Any]) -> str:
        """构建分析 Prompt"""
        data = context.get("data", {})
        indicators = context.get("indicators", {})

        prompt = f"""请基于以下数据进行分析：

当前价格：{data.get('current_price', 'N/A')}
均线系统：
  - MA5: {indicators.get('ma5', 'N/A')}
  - MA10: {indicators.get('ma10', 'N/A')}
  - MA20: {indicators.get('ma20', 'N/A')}
  - MA60: {indicators.get('ma60', 'N/A')}

MACD:
  - DIF: {indicators.get('dif', 'N/A')}
  - DEA: {indicators.get('dea', 'N/A')}
  - Histogram: {indicators.get('histogram', 'N/A')}

RSI: {indicators.get('rsi', 'N/A')}

识别到的形态：{context.get('patterns', '无明显形态')}

请输出分析报告。"""
        return prompt

    def parse_response(self, response: str) -> Dict[str, Any]:
        """解析技术面分析结果"""
        return {
            "agent": "technical",
            "score": 0,  # TODO: 解析评分
            "trend": "",  # TODO: 解析趋势
            "support_levels": [],
            "resistance_levels": [],
            "recommendation": "",
            "stop_loss": 0,
            "raw_response": response,
        }
