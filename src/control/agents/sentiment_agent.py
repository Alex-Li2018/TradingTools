"""
Sentiment Agent - 情绪面分析 Agent
"""

from typing import Dict, Any

from .base import BaseAgent


class SentimentAgent(BaseAgent):
    """情绪面分析 Agent"""

    def __init__(self, config: Dict = None):
        super().__init__("sentiment", config or {"temperature": 0.2})

    def get_system_prompt(self) -> str:
        return """你是一位市场情绪分析专家，擅长从舆情和情绪角度分析股票。

分析风格：
- 综合新闻舆情和社交媒体
- 识别情绪极端点
- 善于发现预期差
- 逆向思维，警惕一致性

输出要求：
1. 整体情绪倾向（乐观/中性/悲观）
2. 情绪极端程度（正常/偏热/过热/偏冷/过冷）
3. 情绪面评分 (0-100)
4. 情绪面风险提示
5. 舆情热点和关注点"""

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """执行情绪面分析"""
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
        sentiment = context.get("sentiment", {})

        prompt = f"""请基于以下数据进行分析：

新闻舆情：{sentiment.get('news', 'N/A')}
社交媒体：{sentiment.get('social', 'N/A')}
热度指数：{sentiment.get('heat_index', 'N/A')}
公告解读：{context.get('announcements', 'N/A')}
市场情绪指标：{sentiment.get('market_mood', 'N/A')}

请输出分析报告。"""
        return prompt

    def parse_response(self, response: str) -> Dict[str, Any]:
        """解析情绪面分析结果"""
        return {
            "agent": "sentiment",
            "score": 0,
            "sentiment": "",
            "extreme_level": "",
            "recommendation": "",
            "raw_response": response,
        }
